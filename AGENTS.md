# agents.md
- Never modify anything in data/raw/ .
- After every filter, merge or drop, print the number of rows and the reason.
- Every number in a write-up comes from a file in results/ ; name the script that made it.
- Follow plan.md. Ask before changing anything in it, and list every analysis choice you make.
- Fix random seeds, and log the prompt, output and model name of every model call.
- No causal claims unless the design supports them. Say "I am not sure" when you are not.

- Read data/README.md before touching the data.
- Derive every unit from the formula in data/raw/metadata.txt and write the formula next to it.
- Before writing any number, check that it appears in a results/ file. If it does not, add it to the script, rerun it, then write it. 
- When you explain why two numbers differ, test the explanation in code (e.g. turn the option off and recompute) before writing it.
- Describe results year by year or coefficient by coefficient from the table, and apply every criterion written in the plan before summarising.
- Write every model formula in full in the plan and check that the term whose coefficient answers the question is in it.
- When significance depends on a small-sample correction, report the result under each standard convention and say which one is which.
- Before calling something verified, say what result of the check would have proved you wrong.
- Event-study coefficients are relative to the omitted year: describe them that way, never as a level difference between groups.
- Run every script with uv run so all results come from the project environment.
