-- Roll up the two fact tables separately. Joining them at route level would
-- charge the fixed opening cost once per customer.
CREATE VIEW supply AS
SELECT scenario, count(*) AS sites, group_concat(site, ' / ') AS network,
       sum(fixed_cost) AS opening, sum(capacity) AS capacity, max(load/capacity) AS peak
FROM (SELECT * FROM sites ORDER BY scenario, site) GROUP BY scenario;

CREATE VIEW flows AS
SELECT scenario, sum(units * unit_cost) AS service, sum(units) AS demand,
       sum(counted) AS assignments, count(DISTINCT customer) AS customers
FROM routes GROUP BY scenario;

CREATE VIEW kpis AS
WITH costs AS (
 SELECT s.*,f.*,opening+service AS total FROM supply s JOIN flows f USING(scenario)
), relative AS (
 SELECT *,max(CASE WHEN scenario='Base' THEN total END) OVER () AS reference FROM costs
)
SELECT m.scenario,m.feasible,m.required,sites,network,round(opening,2) AS opening,
 round(service,2) AS service,round(total,2) AS total,round(total-reference,2) AS delta,
 round(100*(total/reference-1),2) AS change_pct,round(total/demand,3) AS unit_cost,
 round(capacity,2) AS capacity,round(100*peak,2) AS peak_pct,assignments,customers
FROM manifest m LEFT JOIN relative r ON r.scenario=m.scenario ORDER BY m.rowid;
