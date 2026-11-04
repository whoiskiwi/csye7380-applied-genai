# Loss breakdown (round4)

Red patients by the first phase that made their window impossible (counts summed over runs).

| policy | served | lost before free | waited for ambulance | non-matched hospital | farther matched hospital | total |
|---|---|---|---|---|---|---|
| B0 | 139 | 306 | 34 | 44 | 6 | 529 |
| B1 | 225 | 276 | 96 | 22 | 2 | 621 |
| MA | 279 | 173 | 104 | 31 | 8 | 595 |
| MA-NoNeg | 279 | 185 | 112 | 27 | 7 | 610 |

By origin of the red patient:

| origin | policy | served | lost before free | waited for ambulance | non-matched hospital | farther matched hospital |
|---|---|---|---|---|---|---|
| background | B0 | 44 | 147 | 0 | 18 | 0 |
| background | B1 | 78 | 110 | 2 | 19 | 0 |
| background | MA | 131 | 48 | 3 | 27 | 0 |
| background | MA-NoNeg | 129 | 53 | 1 | 25 | 1 |
| deteriorated | B0 | 36 | 60 | 26 | 5 | 3 |
| deteriorated | B1 | 59 | 74 | 85 | 3 | 1 |
| deteriorated | MA | 55 | 63 | 68 | 4 | 6 |
| deteriorated | MA-NoNeg | 56 | 65 | 85 | 2 | 3 |
| major free | B0 | 58 | 45 | 8 | 0 | 3 |
| major free | B1 | 60 | 45 | 8 | 0 | 1 |
| major free | MA | 70 | 18 | 24 | 0 | 2 |
| major free | MA-NoNeg | 67 | 21 | 23 | 0 | 3 |
| major trapped | B0 | 1 | 54 | 0 | 21 | 0 |
| major trapped | B1 | 28 | 47 | 1 | 0 | 0 |
| major trapped | MA | 23 | 44 | 9 | 0 | 0 |
| major trapped | MA-NoNeg | 27 | 46 | 3 | 0 | 0 |

Hospital-choice ceiling: served share if every hospital-choice loss had been avoided.

| policy | patients | served_rate | lost_to_hospital_choice | ceiling_served_rate |
|---|---|---|---|---|
| B0 | 1691 | 0.668 | 221 | 0.799 |
| B1 | 1691 | 0.765 | 26 | 0.780 |
| MA | 1691 | 0.732 | 176 | 0.836 |
| MA-NoNeg | 1691 | 0.719 | 178 | 0.824 |

Mean transport minutes per patient:

| policy | transport_min_mean |
|---|---|
| B0 | 12.030 |
| B1 | 14.400 |
| MA | 13.050 |
| MA-NoNeg | 13.020 |
