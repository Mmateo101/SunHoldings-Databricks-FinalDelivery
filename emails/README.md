# Thursday emails

Sent every Thursday at 9:00, after the Wednesday 22:00 job closes the week (Thursday to Wednesday).
`build_weekly_emails.py` builds them from the final tables, stores them in `weekly_emails` and, with `send = true`, sends them
through SMTP (secret scope `stack_overflow_mail`). Recipients and their restaurants come from `stakeholder_scope`.
Rendered examples with real (anonymized) data: `demo/` → *Thursday emails*, and `demo/screens/shot_emails*.png`.

## 1 · Store manager: "Your week"

```
Subject: Restaurant 041 · your week (Aug 13–Aug 19)
To: store manager of Restaurant 041

Hi, here is how Restaurant 041 did last week compared with the week before.

YOUR WEEK
  Gross sales     $38.7K   −4.1% vs last week
  Checks          835      −3.2%
  Average check   $46.32   −0.9%
  Card tips       13.6%    +0.1 pts

DISCOUNTS
  Given away      $1,910   +82.9% vs last week
  Share of sales  4.94%    +2.3 pts
  Chain average   3.60%    → you are above the chain

CODES THAT COST THE MOST
  1. GST CORECT  $295 (56 uses)
  2. TASTE       $264 (60 uses)
  3. TEMP        $167 (44 uses)

[Open the General dashboard]
Store managers see their own restaurant only. Employee risk goes to the regional manager.
```

## 2 · Regional manager: "Employees to review first"

```
Subject: Employees to review first · week of Aug 13–Aug 19
To: regional manager (their restaurants)

These are the employees to review first in your restaurants, ordered by priority and risk.
Each ID opens their expedient.

REVIEW FIRST
  Employee  Restaurant      Priority  Risk  Trend     Why
  E-0295    Restaurant 041  P1        98%   ▲ Rising  Discounts on 37% of checks vs 13% usual at the store (top 1%) …
  …         (top 5–10)

MANAGERS TO WATCH
  M-464 (Restaurant 041): risk 51% · 73 approvals · 0% own · 66% to one employee
  …

[Open the Risk dashboard]
The risk ranks who to look at first. It is not proof of fraud: check the expedient and talk with the employee.
```

## 3 · Upper management: "Week summary"

```
Subject: Week summary · Aug 13–Aug 19
To: upper management

The chain in one minute.

SALES AND DISCOUNTS
  Gross sales     $4.86M   −2.3% vs last week
  Discounts       $174.7K  +5.4%
  Discount rate   3.60%    +0.3 pts

RISK
  Employees to review (P1)  21    (12 last week)
  P2 · next in line         116   (120 last week)
  Rising employees          68    growing vs their own history
  Unusual managers          15    risk ≥ 50%

WHERE TO LOOK
  Restaurant 079: 2 employees at priority 1
  Restaurant 004: 1 employee at priority 1
  Restaurant 014: 1 employee at priority 1

[Open the dashboards]
No individual names: regional managers handle the reviews.
```

The numbers above are the week of Aug 13, 2026 from the demo (anonymized).
