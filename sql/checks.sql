-- The query returns violations only.
SELECT scenario,'unserved demand' AS issue,customer AS id
FROM routes GROUP BY scenario,customer
HAVING abs(sum(share)-1)>0.00001 OR abs(sum(units)-max(demand))>0.0001
UNION ALL
SELECT r.scenario,'closed route',r.site FROM routes r
LEFT JOIN sites s USING(scenario,site) WHERE s.site IS NULL
UNION ALL
SELECT scenario,'capacity exceeded',site FROM sites WHERE load>capacity*"limit"+0.0001
UNION ALL
SELECT scenario,'coverage',-1 FROM kpis WHERE feasible=1 AND
 (customers IS NULL OR customers<>15 OR abs(required-(SELECT sum(units) FROM routes r WHERE r.scenario=kpis.scenario))>0.0001);
