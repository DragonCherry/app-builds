# Install list editor

This independent branch of DragonCherry/app-builds stays outside the rewritten Pages history.
Check out feature/page-tools at ~/Documents/Projects/App/app-builds-tools alongside
App/app-builds and MobileReleaseKit. Run /usr/bin/python3 -B test_page.py.
Keep this checkout trusted and clean. Never run code from the Pages branch.
MobileReleaseKit calls render.py after generating the list when page.json exists.

Agents use the AP tool catalog documented in AutomaticPublisher/docs/communications.md.
The local entry point ./page reads one JSON object from stdin. Use {"action":"status"} first.
For preview or publish supply action, base (current full sha) and changes (partial settings).
Order is a list of bundle IDs to put first. Names and notes are full replacement maps.
Empty maps and arrays restore defaults. Use verify to compare both live files with main.

The worker holds the shared publisher lock, fetches a private temporary checkout, and pushes
only index.html and page.json by fast-forward. Never edit the shared build checkout. If push
is uncertain, check status and verify before doing anything else. Revert by previewing and
publishing the previous settings against the current sha. No build, R2 or store access needed.
