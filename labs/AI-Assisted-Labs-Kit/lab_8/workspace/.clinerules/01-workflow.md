# Workflow
- Read the task, then the files it names, before you write code.
- Make the smallest change that meets the contract. Do not refactor unrelated code.
- Run the contract check yourself and fix your code, not the check.
- Work only inside this folder, with relative paths. Do not search parent folders or the source code of installed packages.
- Write a long file in parts of at most 3,000 characters: create it with the first part, then add the next one. Larger edits fail.
- Run only the check file named under "Done when", never the whole suite: the checks of later tasks must still fail.
- Create only the files named under "Deliver". No helper, debug or `sitecustomize.py` files.
- When the contract check passes and lint is clean, finish at once with a short summary.
- After two failed attempts at the same problem, stop and report what you tried.
