# Speaker script · Sun Holdings Fraud Analysis (≈ 6 minutes, 45 Spaces)

One line per Space. **▶** = press Space. Numbers are from the week of Aug 13, 2026 (the last full week of data).
If you run long, cut the lines marked *(optional)*.

## 1 · Cover (1 Space)
▶ "We are Team Stack Overflow. This is our Sun Holdings fraud analysis: how to find discount fraud at Applebee's, week after week."

## 2 · Our goal (2 Spaces)
▶ "Our goal: help Sun Holdings' stakeholders **identify the employees whose behaviour may signal discount fraud**, by comparing every employee **against themselves** and **against their peers**, every week."
▶ "And each stakeholder sees what they need: store managers, regional managers, upper management, and auditors and the BI team."

## 3 · The measures (2 Spaces)
▶ "These are the measures for every employee and week. A red pin means fraud shows up as a **high** value: discounting more often, discounts paid in cash or with no tip, full comps, discounts followed by voids."
▶ "Managers get their own four: approvals per check, self-approval, approvals concentrated on one employee, and approved voids."

## 4 · Bayesian Network (6 Spaces)
▶ "To turn all these measures into one number we use a Bayesian network. This is Bayes' rule: the probability of fraud, given the data."
▶ "This term is the starting point: how common fraud is before we look at anyone's week. We chose **3 %**, for everyone."
▶ "This term is where the data enters: each measure pushes the probability up when it is unusually high for that store, or down when it is normal."
▶ "The result is one number per employee per week. The typical employee ends at **2.3 %**: their data lowers them. But **53 employees** end above 50 %, and the highest reaches **98 %**."
▶ "The network also has memory, a Markov chain: this week starts from last week. Someone who ended at 60 % starts the next week at 32.5 %, not back at 3 %."
▶ "And we compare everyone against their own past: rising, spike, stable or falling. Ranking plus trend gives the priority. **P1 High**: top 5 % of the week and rising or spiking, review first. **P2 Medium**: top 5 % but stable, or rising, review next. **P3 Low**: top 5 to 10 %, or a one-week spike, watch them."

## 5 · Tables (3 Spaces)
▶ "All of this lands in final tables in Databricks, one row per employee and week. The regional manager sees their restaurants, ranked, with the reason in plain words."
▶ "Upper management sees every restaurant: sales, discount share against the chain, and how many P1 employees each one has."
▶ "And auditors and BI get every column, including the risk. Every week, a review list."

## 6 · Our deliverables (30 Spaces)
▶ "These are our deliverables, and who gets each one. The final tables are the base."

**Dashboard 1 · General** (for regional managers, upper management and auditors)
▶ "First, how the business is doing: total sales this week, and the change against last week."
▶ "Sales per week: the selected week in dark, the rest in grey."
▶ "When do we sell? Friday and Saturday evenings carry the week."
▶ "Discounts as a share of sales, week by week, against the whole chain."
▶ "Who discounts the most? In red, restaurants above 1.5 times the chain."
▶ "And is it every week? One restaurant against the chain." *(optional)*
▶ "General goes into the board."

**Dashboard 2 · Risk** (upper management and auditors)
▶ "Risk starts with who to review first: **21 employees at P1 High** this week, 9 more than last week."
▶ "Who goes first, and why: the risk and the reason in words. One click opens the expedient."
▶ "Is the list growing? P1 employees per week."
▶ "Managers approving unusually: two or more of their four signals are high."
▶ "Which managers, with their approvals and how much goes to one single employee."
▶ "And what makes them unusual." *(optional)*
▶ "Risk goes into the board."

**Dashboard 3 · Employee expedient** (regional managers for their employees, upper management, auditors)
▶ "The expedient: search any employee. This one is at 98 %, P1 High, top 1 % of the week."
▶ "Who supervises them now."
▶ "Every manager who approved their discounts, and when."
▶ "Week by week against a typical employee."
▶ "Their Bayesian risk each week, coloured by priority."
▶ "What is unusual this week, against their own usual."
▶ "And what to check, with a summary written by AI inside Databricks from the same numbers."
▶ "The expedient goes into the board."

**Thursday email** (store managers get only this one)
▶ "Every Thursday at 9, each reader gets one email with the week that just closed."
▶ "One sentence first: what to do this week."
▶ "The list, ordered by risk."
▶ "The store manager gets their week: sales, checks and discounts against the chain."
▶ "The regional manager gets who to review first, and the managers to watch."
▶ "Upper management gets the week in numbers, with no names."
▶ "And that is the full solution: every stakeholder, every product, built and scheduled on Databricks."

## 7 · Questions (1 Space)
▶ "The risk ranks who to look at first; it is not proof of fraud. Thank you. Questions?"

---
**Likely questions**
- *Why 3 %?* It is our assumption of how common fraud is before seeing the data; there are no confirmed fraud cases to fit it. It only sets the starting point: the data moves each employee from there.
- *What is the final probability?* There is one per employee per week: typical 2.3 %, 53 above 50 %, highest 98 % (week of Aug 13).
- *Why not use the % directly for priority?* Because we also want the trend: someone in the top 5 % who is getting worse goes first.
- *Is a P1 a fraudster?* No: it is who to review first. The expedient tells the manager what to check.
