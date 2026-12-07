# Final presentation · Sun Holdings Fraud Analysis (Noir)

Open `index.html` through a local server (`python -m http.server 8792` at the repository root → `/06_presentation/`).
Space or Enter ▶ · ← back · F full screen · P pen · H highlight · X clear.

45 steps, about 6 minutes:

1. **Cover**: Sun Holdings Fraud Analysis · team
2. **Our goal and the stakeholders**: help the stakeholders identify the employees whose behaviour may signal discount fraud, comparing each employee against themselves and against their peers; store managers, regional managers, upper management, auditors & BI
3. **The measures**: the employee signals and the 4 manager signals
4. **Bayesian Network**: Bayes' rule, big, as a fraction: P(fraud | data) = P(fraud) · Π P(measureᵢ | fraud) / P(data). Click 1: P(fraud) = how common fraud is, we chose 3 %. Click 2: Π P(measureᵢ | fraud) = where the data enters, with one card per measure tied to it. Click 3: the result (typical employee 2.3 %, 53 above 50 %, highest 98 %). Then the Markov memory (this week remembers last week) and the trend against their own past, with the priority rule (P1 High · P2 Medium · P3 Low)
5. **Tables**: the final tables as sheets of a folder, one per reader (regional managers, upper management, auditors & BI), rendered from `data.json → tables` (`build_tables.py`): every week, a review list
6. **Our deliverables**, one continuous scene: a board of who gets what (stakeholders × products) fills up column by column. Store managers get only the Thursday email; the General dashboard goes to regional, upper management and auditors; the Risk dashboard to upper management and auditors; the expedient to regional managers (their employees), upper management and auditors. For each product the deck zooms from its column into the screenshot, a red box moves on each Space with a tag, and the screenshot shrinks back into its column: final tables → General → Risk → Employee expedient → Thursday emails (in an Outlook-style window, then the three side by side; `img/src/outlook.html`)
7. **Questions**

Numbers come from `data.json` (built in the team's analysis, IDs masked) and the screenshots in `img/shots/` (taken from 02–05 with
headless Chrome, `?shot=1`). Box positions are computed with the dashboards' own grid (`js/tour.js`).
