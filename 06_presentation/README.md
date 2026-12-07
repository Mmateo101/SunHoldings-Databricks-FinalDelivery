# Final presentation · The Discount Case (Noir)

Open `index.html` through a local server (`python -m http.server 8792` at the repository root → `/06_presentation/`).
Space or Enter ▶ · ← back · F full screen · P pen · H highlight · X clear.

39 steps, about 5 minutes:

1. **Cover**
2. **Our goal and the stakeholders**: show every stakeholder how their business is doing and which employees to review first, measured with the signals we read as discount fraud; store managers, regional managers, upper management, auditors & BI
3. **The measures**: 8 employee signals and the 4 manager signals of the model
4. **Bayesian network: what is it for?** 6 signals → P(violation this week); the week-to-week memory; each employee against their own past
5. **One employee, week by week**, and the weekly review list
6. **Building the solution**, one continuous scene: a board of who gets what (stakeholders × products) fills up column by column. For each product the deck zooms from its column into the screenshot, a red box moves on each Space with a tag that says what you can read there, and the screenshot shrinks back into its column as a thumbnail before the next product: final tables → Dashboard 1 · General → Dashboard 2 · Risk → Dashboard 3 · Employee expedient → Thursday emails
7. **Questions**

Numbers come from `data.json` (built in the team's analysis, IDs masked) and the screenshots in `img/shots/` (taken from 02–05 with
headless Chrome, `?shot=1`). Box positions are computed with the dashboards' own grid (`js/tour.js`).
