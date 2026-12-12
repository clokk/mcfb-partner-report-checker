-- Monthly partner report checks. Every flag a staff member sees comes from a
-- query in this file. Nothing here changes a report: it only points at one,
-- says why, and says what a person should do next.
--
-- Inputs (loaded by run.py): reports, by_zip, expected, partners, zips, params.

-- One row per report, with the sums the checks compare.
CREATE OR REPLACE VIEW report_sums AS
SELECT
    r.*,
    age_0_17 + age_18_64 + age_65_plus                          AS ages_sum,
    eth_black + eth_hispanic + eth_white + eth_asian + eth_other AS eth_sum,
    z.zip_sum,
    z.zip_rows
FROM reports r
LEFT JOIN (
    SELECT report_id, sum(people) AS zip_sum, count(*) AS zip_rows
    FROM by_zip GROUP BY report_id
) z USING (report_id);

-- Root causes. When one of these fires, the sums that disagree because of it
-- are not flagged again: staff get one reason per report, the real one.
CREATE OR REPLACE VIEW root_causes AS
SELECT report_id, partner_id, 'extra_zeros' AS check_id,
       format('People served is {}, but the age bands add up to {} and households is {}. '
              || 'It looks like extra zeros were typed: about {} people is likely.',
              total_individuals, ages_sum, total_households, ages_sum) AS reason,
       'Confirm the real number with the partner before it goes into any total.' AS next_step
FROM report_sums
WHERE total_individuals >= 10 * ages_sum
   OR total_individuals > 20 * total_households
UNION ALL
SELECT report_id, partner_id, 'swapped',
       format('Households ({}) is more than people served ({}). Every household has at least '
              || 'one person, so the two numbers look swapped.',
              total_households, total_individuals),
       'Ask the partner to confirm; most likely households is ' || total_individuals
              || ' and people served is ' || total_households || '.'
FROM report_sums
WHERE total_households > total_individuals;

CREATE OR REPLACE VIEW sum_checks AS
SELECT report_id, partner_id, 'ages_dont_add_up' AS check_id,
       format('The age bands add up to {}, but people served is {} ({} {}).',
              ages_sum, total_individuals, CASE WHEN ages_sum > total_individuals THEN 'over by' ELSE 'under by' END, abs(ages_sum - total_individuals)::BIGINT) AS reason,
       'Ask the partner which number is right: the age bands or the total.' AS next_step
FROM report_sums
WHERE ages_sum <> total_individuals
UNION ALL
SELECT report_id, partner_id, 'ethnicity_doesnt_add_up',
       format('The ethnicity counts add up to {}, but people served is {} ({} {}).',
              eth_sum, total_individuals, CASE WHEN eth_sum > total_individuals THEN 'over by' ELSE 'under by' END, abs(eth_sum - total_individuals)::BIGINT),
       'Ask the partner which number is right before the Houston Food Bank survey.'
FROM report_sums
WHERE eth_sum <> total_individuals
UNION ALL
SELECT report_id, partner_id, 'zip_total_doesnt_match',
       format('People by ZIP add up to {}, but people served is {} ({} {}).',
              zip_sum, total_individuals, CASE WHEN zip_sum > total_individuals THEN 'over by' ELSE 'under by' END, abs(zip_sum - total_individuals)::BIGINT),
       'Ask the partner to correct the ZIP breakdown before the ZIP file goes to Houston Food Bank.'
FROM report_sums
WHERE zip_rows > 0 AND zip_sum <> total_individuals;

CREATE OR REPLACE VIEW other_checks AS
-- A blank is not a zero.
SELECT report_id, partner_id, 'blank_not_zero' AS check_id,
       concat_ws(' and ', list_filter([
           CASE WHEN total_households IS NULL THEN 'households' END,
           CASE WHEN total_individuals IS NULL THEN 'people served' END,
           CASE WHEN age_0_17 IS NULL THEN 'ages 0-17' END,
           CASE WHEN age_18_64 IS NULL THEN 'ages 18-64' END,
           CASE WHEN age_65_plus IS NULL THEN 'ages 65+' END,
           CASE WHEN veterans IS NULL THEN 'veterans' END,
           CASE WHEN eth_black IS NULL THEN 'Black (ethnicity)' END,
           CASE WHEN eth_hispanic IS NULL THEN 'Hispanic (ethnicity)' END,
           CASE WHEN eth_white IS NULL THEN 'White (ethnicity)' END,
           CASE WHEN eth_asian IS NULL THEN 'Asian (ethnicity)' END,
           CASE WHEN eth_other IS NULL THEN 'Other (ethnicity)' END], lambda x: x IS NOT NULL)
       ) || ' left blank. A blank is not a zero: it could mean none, or not counted.' AS reason,
       'Ask the partner whether each blank means 0 or unknown. Do not fill in 0 for them.' AS next_step
FROM reports
WHERE total_households IS NULL OR total_individuals IS NULL OR age_0_17 IS NULL
   OR age_18_64 IS NULL OR age_65_plus IS NULL OR veterans IS NULL OR eth_black IS NULL
   OR eth_hispanic IS NULL OR eth_white IS NULL OR eth_asian IS NULL OR eth_other IS NULL
UNION ALL
-- The same numbers sent twice by one partner: flag the later copy.
SELECT b.report_id, b.partner_id, 'duplicate',
       format('Same numbers as {} from the same partner (submitted {} and {}). Probably sent twice.',
              a.report_id, a.submitted_on, b.submitted_on),
       'Confirm with the partner, then count only one of the two.'
FROM reports a
JOIN reports b
  ON a.partner_id = b.partner_id AND a.report_id < b.report_id
 AND a.total_households IS NOT DISTINCT FROM b.total_households
 AND a.total_individuals IS NOT DISTINCT FROM b.total_individuals
 AND a.age_0_17 IS NOT DISTINCT FROM b.age_0_17
 AND a.age_18_64 IS NOT DISTINCT FROM b.age_18_64
 AND a.age_65_plus IS NOT DISTINCT FROM b.age_65_plus
UNION ALL
-- People reported in a ZIP that is not on MCFB's service-area list.
SELECT z.report_id, r.partner_id, 'zip_outside_area',
       format('{} people reported in ZIP {}, which is not in MCFB''s service area{}.',
              z.people, z.zip, coalesce(' (' || zs.town || ')', '')),
       'Ask the partner whether the ZIP is a typo. If not, these people are outside the area MCFB reports on.'
FROM by_zip z
JOIN reports r USING (report_id)
LEFT JOIN zips zs ON zs.zip = z.zip
WHERE coalesce(zs.in_mcfb_service_area, 'no') <> 'yes'
UNION ALL
-- A mobile market dated on a day nothing runs, or outside the month.
SELECT report_id, partner_id, 'date_matches_no_distribution',
       format('Mobile market dated {}{}, but no market is scheduled that day.',
              strftime(date_of_distribution, '%a %b %-d'),
              coalesce(' (' || c.name || ')', '')),
       'Check the market date with the partner or the schedule before counting it.'
FROM reports
LEFT JOIN closed_days c ON c.day = date_of_distribution
WHERE report_kind = 'Mobile market'
  AND (c.day IS NOT NULL
       OR date_trunc('month', date_of_distribution) <> (SELECT month_start FROM params));

-- Everything a staff member should look at, one or more rows per report.
CREATE OR REPLACE VIEW report_flags AS
SELECT * FROM root_causes
UNION ALL
SELECT s.* FROM sum_checks s
WHERE s.report_id NOT IN (SELECT report_id FROM root_causes)
UNION ALL
SELECT * FROM other_checks;

-- Who owes a report and who has sent one.
CREATE OR REPLACE VIEW reporting_status AS
SELECT
    e.partner_id,
    p.label,
    e.report_kind,
    e.reports_due,
    coalesce(r.received, 0) AS received,
    r.last_submitted,
    e.on_link2feed = 'yes' AS on_link2feed,
    p.reports_monthly_by,
    CASE
        WHEN coalesce(r.received, 0) < e.reports_due THEN 'missing'
        WHEN r.last_submitted > (SELECT due_date FROM params) THEN 'late'
        ELSE 'on time'
    END AS status
FROM expected e
LEFT JOIN partners p USING (partner_id)
LEFT JOIN (
    SELECT partner_id, count(*) AS received, max(submitted_on) AS last_submitted
    FROM reports GROUP BY partner_id
) r USING (partner_id);

CREATE OR REPLACE VIEW chase_list AS
SELECT
    partner_id, label, report_kind, reports_due - received AS reports_owed, on_link2feed,
    CASE WHEN on_link2feed
         THEN 'Pull this partner''s November numbers from Link2Feed (MCFB does this itself).'
         ELSE 'Send the reminder below by text or email, then call if no reply in two days.'
    END AS next_step,
    CASE WHEN on_link2feed THEN NULL
         ELSE 'Hi ' || label || ', this is the Montgomery County Food Bank programs team. '
              || 'We haven''t received your November monthly report yet. It was due Thursday, '
              || 'December 3. Could you submit it through the usual Airtable form this week? '
              || 'If you served no one in November, please send the form with zeros so we know. '
              || 'Thank you for everything you do.'
    END AS draft_message
FROM reporting_status
WHERE status = 'missing'
ORDER BY partner_id;

-- Month totals, as received and with flagged reports held out.
CREATE OR REPLACE VIEW month_totals AS
SELECT
    'All reports received' AS basis,
    count(*) AS reports,
    sum(total_households) AS households,
    sum(total_individuals) AS people_served_visits
FROM reports
UNION ALL
SELECT
    'Ready to report now (flagged reports held out)',
    count(*),
    sum(total_households),
    sum(total_individuals)
FROM reports
WHERE report_id NOT IN (SELECT report_id FROM report_flags);

-- The two facts behind each flag, for the page to show side by side.
-- a_* is the value under suspicion, b_* what it was checked against.
CREATE OR REPLACE VIEW flag_evidence AS
SELECT
    f.report_id, f.check_id,
    CASE f.check_id
        WHEN 'extra_zeros'              THEN 'People served'
        WHEN 'swapped'                  THEN 'Households'
        WHEN 'ages_dont_add_up'         THEN 'Age bands'
        WHEN 'ethnicity_doesnt_add_up'  THEN 'Ethnicity'
        WHEN 'zip_total_doesnt_match'   THEN 'People by ZIP'
        WHEN 'blank_not_zero'           THEN 'Blank'
        WHEN 'duplicate'                THEN 'Same as'
        WHEN 'zip_outside_area'         THEN 'ZIP'
        WHEN 'date_matches_no_distribution' THEN 'Market date'
    END AS a_label,
    CASE f.check_id
        WHEN 'extra_zeros'              THEN s.total_individuals::VARCHAR
        WHEN 'swapped'                  THEN s.total_households::VARCHAR
        WHEN 'ages_dont_add_up'         THEN s.ages_sum::VARCHAR
        WHEN 'ethnicity_doesnt_add_up'  THEN s.eth_sum::VARCHAR
        WHEN 'zip_total_doesnt_match'   THEN s.zip_sum::VARCHAR
        WHEN 'blank_not_zero'           THEN regexp_extract(f.reason, '^(.*) left blank', 1)
        WHEN 'duplicate'                THEN regexp_extract(f.reason, 'as (R\d+)', 1)
        WHEN 'zip_outside_area'         THEN (SELECT string_agg(z.zip, ', ') FROM by_zip z LEFT JOIN zips zs USING (zip)
                                              WHERE z.report_id = f.report_id AND coalesce(zs.in_mcfb_service_area, 'no') <> 'yes')
        WHEN 'date_matches_no_distribution' THEN strftime(s.date_of_distribution, '%a %b %-d')
    END AS a_value,
    CASE f.check_id
        WHEN 'extra_zeros'              THEN 'Age bands'
        WHEN 'swapped'                  THEN 'People served'
        WHEN 'blank_not_zero'           THEN NULL
        WHEN 'duplicate'                THEN NULL
        WHEN 'zip_outside_area'         THEN 'People there'
        WHEN 'date_matches_no_distribution' THEN 'Holiday'
        ELSE 'People served'
    END AS b_label,
    CASE f.check_id
        WHEN 'extra_zeros'              THEN s.ages_sum::VARCHAR
        WHEN 'swapped'                  THEN s.total_individuals::VARCHAR
        WHEN 'blank_not_zero'           THEN NULL
        WHEN 'duplicate'                THEN NULL
        WHEN 'zip_outside_area'         THEN (SELECT sum(z.people)::VARCHAR FROM by_zip z LEFT JOIN zips zs USING (zip)
                                              WHERE z.report_id = f.report_id AND coalesce(zs.in_mcfb_service_area, 'no') <> 'yes')
        WHEN 'date_matches_no_distribution' THEN coalesce((SELECT name FROM closed_days WHERE day = s.date_of_distribution), 'none')
        ELSE s.total_individuals::VARCHAR
    END AS b_value
FROM report_flags f
JOIN report_sums s USING (report_id);

-- Unique people by ZIP, from the de-identified Link2Feed visits.
-- Only the Link2Feed partners have a person ID, so only they can be de-duplicated.
-- Anonymous visits have no ID: they are counted as visits and never as people.
CREATE OR REPLACE VIEW month_visits AS
SELECT * FROM visits
WHERE date_trunc('month', visit_date) = (SELECT month_start FROM params);

-- One home ZIP per person for the month: their most recent visit's non-blank ZIP.
CREATE OR REPLACE VIEW person_zip AS
SELECT person_key,
       coalesce(arg_max(home_zip, visit_date) FILTER (WHERE home_zip IS NOT NULL), '(no ZIP)') AS zip,
       count(*) AS visits,
       count(DISTINCT partner_id) AS partners
FROM month_visits
WHERE person_key IS NOT NULL
GROUP BY person_key;

CREATE OR REPLACE VIEW unique_people_summary AS
SELECT
    (SELECT count(DISTINCT partner_id) FROM month_visits) AS partners,
    (SELECT count(*) FROM month_visits) AS visits,
    (SELECT count(*) FROM month_visits WHERE person_key IS NULL) AS anonymous_visits,
    (SELECT count(*) FROM person_zip) AS unique_people,
    (SELECT count(*) FROM person_zip WHERE partners > 1) AS people_at_several_partners,
    (SELECT count(*) FROM person_zip WHERE zip = '(no ZIP)') AS people_without_zip,
    (SELECT sum(n) FROM (SELECT count(DISTINCT person_key) AS n FROM month_visits
                         WHERE person_key IS NOT NULL GROUP BY partner_id)) AS sum_of_partner_uniques;

CREATE OR REPLACE VIEW unique_people_by_zip AS
SELECT
    pz.zip,
    zs.town,
    CASE WHEN pz.zip = '(no ZIP)' THEN NULL ELSE coalesce(zs.in_mcfb_service_area::BOOLEAN, false) END AS in_area,
    count(*) AS unique_people,
    sum(pz.visits) AS visits
FROM person_zip pz
LEFT JOIN zips zs ON zs.zip = pz.zip
GROUP BY ALL
ORDER BY unique_people DESC;

-- The same count for the month before, from the same visit file, for change by ZIP.
CREATE OR REPLACE VIEW prev_person_zip AS
SELECT person_key,
       coalesce(arg_max(home_zip, visit_date) FILTER (WHERE home_zip IS NOT NULL), '(no ZIP)') AS zip
FROM visits
WHERE date_trunc('month', visit_date) = (SELECT month_start - INTERVAL 1 MONTH FROM params)
  AND person_key IS NOT NULL
GROUP BY person_key;

CREATE OR REPLACE VIEW unique_people_by_zip_vs_prev AS
SELECT u.*, p.prev_people,
       u.unique_people - p.prev_people AS change,
       round(100.0 * (u.unique_people - p.prev_people) / nullif(p.prev_people, 0), 0) AS change_pct
FROM unique_people_by_zip u
LEFT JOIN (SELECT zip, count(*) AS prev_people FROM prev_person_zip GROUP BY zip) p USING (zip)
ORDER BY u.unique_people DESC;
