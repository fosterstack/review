# A review from start to merge, on a branch that asks for approvals

Read this when you run, start or rule a review of a pull request whose base branch's GitHub rules require
approvals (REV-14). The count is the repository's: "cache requires two approvals from two reviewer companies. ops
and www require one approval, from one reviewer." (the owner, docs/ratify/2026-12-05-approvals-per-repo.md). On a
branch that asks none the old process stands. The rules are the owner's decision
docs/ratify/2026-11-25-audit-reviewers-and-approvals.md ("the Nov 25 file") with rules 5 and 6 as
docs/ratify/2026-11-28-gemini-backup-and-releases.md ("the Nov 28 file") changes them, and with rules 7, 8 and 11
as docs/ratify/2026-12-06-review-rounds.md ("the Dec 6 file") changes them; this page says only how.
The Dec 6 file's flow, and what of it runs today: (1) round 1 blind and at once: NOT YET, the seats still run
one after the other and a later seat is given the earlier seats' reviews (step 2), until the program gives a
round-1 reviewer no other reviewer's text and one trial of three seats at once is measured; (2) the audit rules
each finding: as before (step 4); (3) later rounds one seat at a time, each confirming a finding or clearing it:
YES, steps 6 and 7; (4) the approvals the branch asks, on the final code: as before; (5) the audit's last word
before the merge: YES, steps 4 and 6a. The visible mark (a review that does not pass posted as "changes
requested", cleared by a reviewer) is NOT YET built: until it is, a review that does not pass is a comment, and
a seat "clears" a finding by listing it as cleared in its own review.
The program that runs one reviewer is box/review.md's: `sudo -n /opt/harness/bin/review REVIEWER REPO PR KIND`,
REVIEWER one of gpt, grok, claude, gemini, KIND one of first, follow-up, final. It was proven end to end on
cache#1142 (Dec 4 2026).

## Who sits
- The order is gpt, grok, claude, gemini (Nov 28 file, rule 1). A reviewer "cannot run" when the program ends 3:
  it is down, erroring, out of allowance or refuses. Then the next in the order sits; the report says which.
- Round 1 on cache: the first two of gpt, grok, claude that can run. gemini sits on an ordinary pull request
  only when fewer than two of those three can run (Nov 28 file, rule 2). Round 1 on ops and www: the first of
  the order that can run, alone; its approval is the one approval, and GitHub merges on it.
- In every repository, a pull request that changes a short-list file (a row of docs/review-list.md): gpt, grok
  and claude, gemini only as backup (rule 3). A release branch into main: gemini too (rule 4).
- Fewer reviewers able to run than the round asks: the pull request waits and is tried again in the same order
  (Nov 25 file, rule 9). Nobody approves in a reviewer's place.

## The run, in order
1. The lane that opens the pull request turns on GitHub's auto-merge for it at once, as a merge commit:
   `gh pr merge N --repo fosterstack/REPO --auto --merge` with the lane pass. From then GitHub merges it the
   moment the approvals its branch asks and green checks stand on its head. (On ops gh answers "The merge
   strategy for main is set by the merge queue": expected, ops has a merge queue; auto-merge is on all the same.) Nothing else merges it, but
   the owner on ops and www: their rules let the Repository admin role bypass, for pull requests only (his
   sitting of Dec 5 2026; cache has no bypass). Each time he does is a report to the box fixer (MRG-3).
   One case apart: a pull request whose round asks more reviewers than its branch asks approvals (a short-list
   file, in any repository) is opened as a draft with auto-merge off, and the lane makes it
   ready and turns auto-merge on only when every reviewer of that round has approved on that head. GitHub's
   count cannot carry "all four for the files on the short list" (Nov 25 file, rule 6): it would merge at its
   own count, before the last reviewer had answered (the advisor's ruling of Dec 5 2026).
2. Round 1: the lane runs each round-1 reviewer with KIND `first`, one after the other, and reports each exit
   code (0 approved, 1 findings, 3 cannot run) and the program's one line.
3. Every reviewer of round 1 approves: GitHub merges. That is the whole review; no follow-up and no final run
   (the advisor's ruling of Dec 4 2026 on rule 8: on cache the ending is two approvals of two companies, and
   with no fix there is no later round, rule 2).
4. Findings: the lane at once converts the pull request to a draft and turns auto-merge off (GitHub merges no
   draft): from its first finding the merge waits for the audit's last word (Dec 6 file, rule 5; step 6a).
   The lane hands the round over as a folder /srv/lane-outbox/LANE/REPO-N-rK/ (state.md, the public
   reviews as reviews.json, diff.patch) and reports "almost idle: audit round needed"; from it the advisor
   starts the review orchestrator for that pull request, as today. It rules every
   finding "fix it", "not worth it" or "wrong" in the audit record. The lane then posts the rulings on the pull
   request as ONE comment, because the next reviewer reads the pull request and nothing else. On a public
   repository (cache, www) that comment holds the "fix it" items only, one plain line each, and nothing of ours:
   no decision file names, no rule numbers, no reviewer or folder names, and no detail of a security finding
   (Nov 25 file, rule 17; A13; PROD-6). On ops the whole rulings may stand.
   A security finding ruled "not worth it" or "wrong" goes back once to the reviewer that raised it, with the
   reason: the comment gives the reason in one plain line (on a public repository without the finding's detail),
   the lane runs that reviewer once more, KIND `follow-up`, and the ruling on its answer is final (rule 14). The
   reason itself, with its detail, reaches a follow-up or final reviewer privately: the review program gives it the
   review orchestrator's rulings as `rulings.md` (review.md), so a finding ruled against is not raised again.
   On a public repository a "fix it" security finding that is also in a released version leaves this path: it
   goes the GitHub security advisory way, and the lane pushes no fix for it to the pull request (rule 17).
5. The lane fixes what is ruled "fix it", and only that, in one push. The push dismisses the approvals.
   A security finding on a public repository stands in the audit record and in the pull request's comment
   by its one public line only. The review orchestrator rules it, the released-version question of step 4
   included, with its private detail (its run folder's private/). The lane reads that detail with
   `sudo -n /opt/harness/bin/review REPO PR private` (box/review.md, the third use) and puts none of it on
   the pull request, into a commit message, a branch name, a report or a brief: the commit says "security
   fix" and names the file.
6. The later rounds and the ending: one seat at a time, in the order (Dec 6 file, rule 3). The first reviewer of
   the order that can run sits, KIND `follow-up`; a seat whose approval the fix's push dismissed sits again. It
   reviews the code that fixed the findings since the last round and nothing else ("the next round only reviews
   the code that fixed the request for changes", the owner, Dec 6 2026). It is given the earlier reviews
   (record.md) and the rulings (rulings.md), and for every finding it either confirms it or lists it as
   cleared, and approves when none is left. It writes the whole list of findings, rulings and confirmed fixes
   above its `PRIVATE:` line; the program keeps what is below that line on the box for the next reviewer and
   posts only what is above.
   A seat that reports findings does not end the round: the next in the order that can run sits, KIND
   `follow-up`, on the same head, with that seat's review before it. It confirms a finding (step 7) or lists it
   as cleared and approves; a finding the rulings closed is cleared by them. So on until the approvals the
   branch asks stand on the head: on ops and www one; on cache two of two companies, the second approving
   seat with KIND `final` (it checks the list the seat before it wrote).
6a. The last word: when those approvals stand, the lane hands the approved head over as at step 4 (the folder
   /srv/lane-outbox/LANE/REPO-N-rK/ with state.md, the public reviews as reviews.json and diff.patch, K the
   round this last word belongs to), reports "almost idle: last word needed", and the advisor
   starts the review orchestrator for that pull request once more. On its CLEAR for that exact head the lane
   marks the pull request ready and turns auto-merge on, and GitHub merges. No CLEAR: its rulings say what is
   open, and step 4 runs again. A pull request that stays the owner's (the last section: a decision file, an
   owner-hold, a destroy, a release branch into main, copy that goes live) leaves draft and gets auto-merge
   only when both stand for the same head: this CLEAR and the advisor's note. CLEAR alone lifts no hold. A pull request that never had a finding was never made a draft by step 4 and
   merges on its approvals, as step 3 says.
7. A seat confirms a finding, or raises a new one in the fixing code: steps 4 to 6 again, and only while a fix
   could hold a bug or a real security hole (Nov 25 file, rule 2). Rounds are counted for the pull request and
   never reset. At round 9 the same reviewers approve and what is still open goes to the first-patch list
   (rule 10).
8. A red required check is the coder's to mend, never a round. The lane on that pull request reruns it once on
   unchanged code (MRG-10), then mends the check or the code.

## A Dependabot pull request
It has no path of its own. Once a lane has it (MRG-11), it is run exactly as above, review and approvals
included: "dependabot is just lane work like any feature" (the owner, Dec 4 2026;
docs/ratify/2026-12-04-dependabot-reviewed-like-a-feature.md).

## A pull request that stays the owner's
What stays his (Nov 25 file, rule 19; MRG-6): a change to his decision files, a destroy, release tags, a pull
request under owner-hold, a release branch into main, and copy that goes live without a release (the website,
main's README). Customer text into cache's develop is not held, though develop's pages are public: it merges
on its reviews (docs/ratify/2026-12-08-customer-text-into-develop.md), and PII in it blocks the merge as in
any public change (A12). GitHub's auto-merge reads no label, so on these branches a hold is a draft and
nothing else: GitHub merges no draft.
1. Such a pull request is opened as a draft, and auto-merge is not turned on. Its review runs on the draft as
   above; approvals on a draft merge nothing.
2. It leaves draft only on the advisor's note for it. The note names the pull request, its head in full (40
   hex) and the hold, and gives what lifts that hold:
   - a decision file: that the advisor compared it with his words, byte for byte;
   - copy that goes live (the website, main's README) and owner-hold: his go in his own words, quoted, with
     their time (his word of Dec 4 2026: the advisor's record of his go, for that exact head, is what the box
     merges on);
   - a destroy: his approving review on GitHub, on that head (MRG-5);
   - a release branch into main: his go for that merge, with his tag (REL-4).
   A release tag is no pull request and is his alone (REL-2). A note with a short head, with another head than
   the pull request's now, with no quoted words where his go is asked, or for a destroy whose head lacks his
   approving review, is no note: the lane reports it and changes nothing.
3. On the note the lane reads the pull request's head on GitHub, sees it is the note's, marks it ready and turns
   on auto-merge. With its approvals on that head GitHub merges at once.
4. After the note nobody pushes to it. If a push happens all the same, the lane's first act, before any
   reviewer runs, is to turn auto-merge off if it is on and convert it back to a draft; the approvals are gone
   with the push, and the note no longer names the head. It then needs both again.
5. A hold set on a pull request that is already open and ready: whoever sets it has a lane convert it to a
   draft in the same act. A label alone holds nothing.
