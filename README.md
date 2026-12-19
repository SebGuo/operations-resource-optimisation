[Sebastian Guo](https://github.com/SebGuo) &nbsp; / &nbsp; **A02** &nbsp; / &nbsp; Operations strategy &nbsp; / &nbsp; [Case study](https://sebguo.github.io/cases/a02/) · [Portfolio](https://sebguo.github.io/)

# Operations Strategy & Resource Optimisation

**Site selection, demand allocation and capacity planning under uncertainty**

**[Live dashboard ↗](https://sebguo.github.io/operations-resource-optimisation/)** · [All UPF cases](https://sebguo.github.io/upf-business-analytics/) · [Scenario results](results/scenarios.csv) · [Optimisation model](optimise.py) · [SQL checks](sql/checks.sql)

Should a network open a sixth site, reserve spare capacity or reroute existing demand?

**UPF-BSM · Prescriptive Analytics** · 15 customer zones · 10 candidate sites · 19 scenarios · Python, SciPy HiGHS and SQL

![Network plan and site utilisation](preview.png)

## Executive summary

**Keep the five-site footprint for current demand. Prepare site 6 if demand approaches 30% above plan.** Before committing, measure physical throughput separately from the number of split orders.

| Evidence | Decision | What would change it |
|---|---|---|
| Sites 1, 4, 5, 7 and 9 serve 1,479 units for 33,018.65. Sites 5 and 7 run at capacity. | Price a 10% reserve at 276.51 extra per year, or 0.84%. | Buy the reserve if the expected loss avoided exceeds the premium. |
| Losing site 5 raises cost by 4,409.09, the largest increase across the five outage cases. | Test substitute routes for site 5 first. | Add repair time and outage probability before allocating a resilience budget. |
| A 10% reduction in the opening budget raises total cost by 5.39%. | Evaluate the combined opening and service budget. | Reconsider if supplier rates or available locations change. |
| Sending each customer to just one location adds 189.30. | Estimate whether simpler routing saves more than this amount. | Measured handling time and coordination costs determine the answer. |

## Business context and data sources

The UPF group assignment combined a capacity forecast with a capacitated facility location problem. The original notebook used Gurobi. This independent implementation uses the open-source HiGHS solver through SciPy and reproduces the selected sites and total at two decimals. The 15 demand quantities and 150 service rates come from the case. Each demand value is repeated once per candidate site in [network.csv](data/network.csv). Sum demand once per customer.

The scenario engine, frozen-capacity checks, decision tables, SQL reconciliation and dashboard extend the coursework. The assignment defines annual demand and annual opening costs. This is a classroom network with abstract cost units. There are no observed savings, real site locations or live orders.

## Which constraint changes the decision?

| Demand | Existing five, capacity frozen | Flexible site choice, predicted capacity |
|---|---:|---:|
| +10% | 35,819.17 | 35,823.74 |
| +20% | 38,811.73 | 38,658.91 |
| +30% | Infeasible | 41,397.58 with site 6 |

The two columns use different capacity rules. The fixed version can be cheaper when it preserves throughput that a new allocation would otherwise reduce.

**Check the assumption that drives the recommendation.** With five sites and 30% more demand, the predictive model finds a plan costing 41,899.37. Counted assignments rise from 17 to 44. Every extra assignment increases predicted capacity by about 4.44 units. Small allocations can therefore make the network look larger without additional equipment.

Freezing each incumbent at its baseline capacity leaves 1,826.18 units of supply for 1,922.70 units of demand. Allowing site 6 restores feasibility at 41,424.02. The new site receives no assignment credit in that test. This extrapolates the count to zero, below the training minimum of two, so confirm the new site's capacity directly. These scenarios give a range for planning. The exact opening threshold requires a finer demand grid.

## Measurement and implementation

- [Training code](train.py) uses 72 observations for five-fold model selection and reserves 18 for evaluation. Linear regression scored 369.19 mean squared error against 425.97 for the best tree. Its held-out error was 238.15. The final regression uses all 90 rows and its coefficients are in [model.json](data/model.json).
- [Mixed-integer programme](optimise.py) minimises opening costs plus the cost of each assigned unit. An open site may serve fractions of several customers. Shares for each customer sum to one. A binary flag counts each share of at least 1%, with a 0.000001 separation below the cutoff. Closed sites carry no volume.
- [SQL performance](sql/performance.sql) aggregates opening costs and routes separately before joining. [Reconciliation](sql/checks.sql) checks coverage, closed routes, throughput and totals. Blank costs indicate infeasibility.
- Each outage can reopen other sites immediately. Service quality here means full coverage under a utilisation limit. The case supplies no travel-time targets, opening lead times or penalty data.

## Reproduce

Open the downloaded **index.html** directly in a browser. To run the analysis with Python 3.12 from this folder, use a fresh virtual environment.

~~~sh
python -m pip install -r requirements.txt
python build.py
python -m unittest -v
~~~

The supplied coefficients support a full network re-solve. With the original three-column course file, optionally run the following first.

~~~sh
python train.py /path/to/cflp_training.csv
~~~

Use [site loads](results/sites.csv) and [routes](results/routes.csv) to audit any scenario. Solver versions may select different routes when costs tie. Dashboard narratives and regression tests refer to this benchmark and should be reviewed after changing the inputs.

---

Personal portfolio by Sebastian Guo · MSc in Management, Business Analytics · UPF Barcelona School of Management. The school mark identifies the academic context. This is an independent presentation of the work.
