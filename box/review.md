# review: one reviewer, one pull request, one GitHub review

Decision: docs/ratify/2026-11-25-audit-reviewers-and-approvals.md, "The one piece of code" (owner: "Code it").
Everything that file calls markdown stays markdown: who sits, the order, the rounds, the rulings, blocking. This
program runs one reviewer and posts what that reviewer said under that reviewer's own GitHub account. It is code
because an approval must be the reviewer's own verdict: a session that posted approvals would hold every token.

## The command

`review REVIEWER REPO PR KIND`, run as root (the lane's `sudo -n`). The tokens are root's alone. The reviewing
model runs as that reviewer's own box user, which can read no token file and no other reviewer's sign-in. So
nothing a model can be talked into printing can carry a GitHub token, and no reviewer can post as another.

- REVIEWER: a name in the table box/review/reviewers.json (installed /opt/harness/review/reviewers.json).
- REPO: a repository of ours, lower-case letters, digits and dashes. PR: one to seven digits.
- KIND: first, follow-up or final. It chooses the brief, /opt/harness/review/brief-KIND.md, and nothing else.

It takes these four names only. No text from the caller reaches the reviewer or the pull request.

## Where the work runs

The caller's root is not the box's root. A lane's unit keeps three capabilities and mounts the system read-only
(harness-lane@.service: CapabilityBoundingSet, ProtectSystem=strict), and sudo lifts neither. Inside it the
program could not hand its folder to the reviewer's user, write that user's home or save a private part: from
a lane it ended `cannot run: PermissionError` (Nov 29 2026, the first run a lane ever made). So the program does
its work in a unit of its own, as audit-launch does for an audit round:

1. Started by sudo, it checks what step 1 of its use checks, the names and the row, and refuses there. For the
   grooming use it also reads the packet and refuses one that is empty or too long (step 2 of that use), so a
   refused call starts no unit.
2. Then it starts itself once more, with the same names, as a transient unit of the system: `systemd-run --wait
   --collect --pipe --quiet`, with `MemoryMax=4G` (a lane's own limit no longer holds it), `RuntimeMaxSec=7200` (a
   backstop behind the row's own time limit: a unit that hangs is ended, and the caller reads cannot run),
   `PartOf=harness.target` (a stop of the box stops it) and `PrivateTmp=yes` (the reviewer's folder, private parts
   included, lies in a /tmp of the unit's own that goes with the unit: a unit ended by its time limit, by a stop or
   by hand ends before the program can remove the folder, and step 11 holds whatever happened). The unit has root's
   own powers and none of the caller's mounts. Standard output and error are the caller's, and the packet of the
   grooming use is handed to the unit on its standard input, so the packet, the one line and the reviewer's error
   lines pass unchanged. Nothing else of the caller reaches the unit: no environment and no word beyond the names.
3. Inside the unit the program finds the variable `REVIEW_UNIT` (set with `--setenv` at that start and by nothing
   else: sudo hands on no variable of the caller's; its being there is what counts, not its value), does the work
   and ends with its code plus 10, whatever the end. The first program hands back that code less 10 for 10 to 13.
   Any other end of systemd-run means the unit did not do the work: the one line on standard output is `review:
   cannot run: the unit ended N`, exit 3. So a systemd-run that fails with 1 is never read as findings.

## The table

`{"owner": OUR GITHUB ORGANISATION, "rules": [PATH...], "reviewers": {"NAME": {"user": BOX USER, "seconds": TIME
LIMIT, "run": [ARGV...]}, ...}}`. The model, the read-only switch and the web-search-off switch are words of
ARGV. The program never changes ARGV.

A row may also have `"sign-in": {"env": NAME, "file": PATH}`: a file of root's that holds the tool's sign-in, handed
to that reviewer alone as the environment variable NAME (steps 2 and 5). Only the Claude row has one,
CLAUDE_CODE_OAUTH_TOKEN from /etc/harness/setup-token: the lanes' Claude account, which harness-account switches.
The owner, Nov 27 2026: "I want to sign in on the same account as the lanes, and I need this reviewer account to
be switched automatically." The file is read at each run, so a switch is followed with no sign-in and no restart.
While it runs, that reviewer's process holds the account's token, as every lane's session does.

## What it does, in order

1. Checks the names. Not exactly four, a name that fails, or a reviewer not in the table: refused.
2. Reads the reviewer's token, /etc/harness/reviewer-tokens/REVIEWER, without the white space around it.
   Unreadable or empty: cannot run. A row with a sign-in: its file is read the same way, with the same answer.
3. Reads the pull request from GitHub with that token (`Authorization: Bearer`). Any answer but a 200, here or
   in a later step: cannot run. Not open: refused. Its head in another repository than its base: refused (we
   review no outside code).
4. Makes a new folder under /tmp, the reviewer's user's and closed to every other user, with exactly eight things
   in it: `repo`, a git work tree of OWNER/REPO.git with HEAD at the head commit; `diff.patch`, the pull
   request's changes as git prints them, and `deleted.patch`, the old text of the files it deletes whole (see
   "The diff is git's"); `record.md` (see "What record.md holds"); `brief.md`, the installed
   brief for KIND; `private.md`, the private parts saved for this pull request by earlier runs, oldest first, each
   under its file's name (empty when there are none); `rulings.md`, for the kinds follow-up and final the bytes of
   the review orchestrator's rulings for this pull request, /srv/audit-orch/runs/REPO-PR/rulings.md, when that is a
   regular file of at most 1 MiB, opened from the root with no link followed, and else (and always for the kind
   first: a round-1 reviewer sees no other reviewer's findings, REV-11) an empty file: on a public repository the
   rulings comment holds only the "fix it" lines, so without it a reviewer cannot know a finding was ruled against
   and raises it again (Dec 6 2026, story S41; nothing of it is posted by this program: what is posted is the
   reviewer's own text above its split line, and the brief's `PRIVATE:` rule is the guard on that text); `rules`, a folder with a copy of each PATH of the table's
   "rules" under its last name, a file or a whole folder. The folder stays root's until everything in it is the
   reviewer's user's; it is handed over last.
5. Runs ARGV in that folder as the row's box user, with that user's groups, with no input, under the row's time
   limit. Its environment is HOME (that user's home), USER and LOGNAME (its name), the program's PATH, the
   row's sign-in under its NAME when it has one, and nothing else. The sign-in goes nowhere else: not into ARGV,
   the folder, a message or the record. As root the program's PATH is fixed, /usr/local/bin:/usr/bin:/bin,
   whatever the caller's was: git
   and ARGV are found there. What it prints is the review.
   When the tool has ended, the program tells the box's alarm route whether that reviewer worked, for the
   owner's alert on each reviewer (box/box.md, box-alarm): `/opt/harness/bin/box-alarm reviewer USER up` when the
   tool ended with exit 0, whatever it printed (a refusal and a findings verdict are a live reviewer);
   `... down` when the tool could not be started, ended with any other exit, or ran past its time limit. One
   call, at most 20 seconds, with nothing of its output kept; whatever becomes of it (missing, failing, still
   running at its limit) the run goes on exactly as without it. Nothing else the program stops on is a sign of
   the reviewer, and sends nothing: GitHub's answers, a token or sign-in of ours that is missing, a pull
   request closed meanwhile, the history of a grooming. The grooming use does the same at its step 4.
6. Never passes a sign-in on. For a row with a sign-in, before anything the reviewer printed or its error text
   is read, saved, relayed or posted: if the sign-in's value stands anywhere in either, however the reviewer
   ended (a verdict, none, an exit that is not 0, or the time limit), the run is cannot run with the one line
   `REVIEWER printed its sign-in`, and nothing of either reaches GitHub, the saved record or the caller. A
   model talked into printing its environment would otherwise have its account's token posted for it.
   Then it finds the verdict. Lines are read without their trailing white space. The last line that is not empty must be
   `VERDICT: APPROVE` or `VERDICT: FINDINGS`. Anything else, an exit that is not 0, or the time limit: cannot run.
7. Splits the review at the first line that is exactly `PRIVATE:`. The public part is what stands above it, the
   private part what stands between it and the verdict line. No public text: cannot run (the brief asks the
   reviewer to say above the line that it found a security flaw).
   The public part begins after the last line above the split that is exactly `REVIEW:` (the brief asks for that
   line). What stands before it is the reviewer's working text and is dropped: never posted, never saved. A
   reviewer's tool may print every sentence its model writes during the run (Grok's does; Dec 5 2026, cache#1144),
   and on a public repository such sentences about a flaw would be its details in the open. No such line above
   the split: cannot run, and nothing is posted. An exact `REVIEW:` line below the split: cannot run either, with
   nothing posted and nothing saved: it means a draft with a split line of its own stood in the working text and
   the reviewer began again, so the first split is the draft's and what stands above it is not the review.
   This rule ends the working text, nothing more: after the line the split alone keeps a detail private.
   On a public repository the split is wider, because there a slip in the line's form would post a flaw's details
   for everyone: the split line is the first line that begins with `private:` once everything but its letters a
   to z and its colons is taken out, colons in front are dropped, and upper and lower case count the same. So
   `**PRIVATE:**`, `1. PRIVATE:`, `(private:)`, `: PRIVATE:`, a line indented by spaces or a tab, and
   `PRIVATE: more text` all split; `The word PRIVATE: in a line` does not. A letter of another alphabet is taken
   out like any sign.
   A split line that is not exactly `PRIVATE:` is kept, whole, as the first line of the private part. On a private
   repository only the exact line splits.
8. Reads the pull request again. Not open any more, or a head that moved since step 3: cannot run.
9. Saves a private part that is not empty as /var/lib/box/review/REPO/PR/REVIEWER-HEAD12.md, making the two
   folders when they are missing. Only root can write there, at every level of the path. It is never posted.
10. Posts one review on that exact head commit, under the reviewer's account: an approval for APPROVE, a comment
    for FINDINGS. Its text is the public part, without the verdict line. A post GitHub does not take is not tried
    again: cannot run.
11. Removes the folder, whatever happened.

## The diff is git's

`diff.patch` is made in the folder, not asked of GitHub. The program asks GitHub one question, the merge base of
the pull request's head and its base branch (`/compare/BASE...HEAD`, the base by its name), fetches that commit
and the head into `repo` (one fetch, each at depth 1) and writes what `git diff -D MERGEBASE HEAD` prints. Why:
GitHub refuses its own diff of a pull request over 20,000 lines or 300 files (answer 406), and the owner's rule
sets no such limit ("deleted lines count toward no limit", docs/ratify/2026-11-04-large-prs-one-feature-one-pr.md).
On Dec 7 2026 cache#1184, which deleted 42,891 lines, could not be reviewed by any seat. `-D`: a file deleted
whole is its header alone (that pull request's diff is 2.9 MB with the deleted text and 0.5 MB without; no seat
reads the first). The old text is a file of its own, `deleted.patch`: what `git diff --diff-filter=D MERGEBASE
HEAD` prints, the whole deletions and nothing else, empty when there is none; the briefs tell a reviewer to search
it and never to read it whole. It is a file and not a command because a seat can only do what the table's `run`
gives it: of the seats, only one has a tool that runs a command. On Dec 8 2026 the briefs still named a git
command for the old text, and the Grok seat lost a run on cache#1184 when its tool refused the call. So the rule
for every brief: what a reviewer needs is a file in its folder that a read tool opens; a brief never names a
command. The other half of that rule (Dec 8 2026, story S60): each brief tells the reviewer that nothing in
the folder can be run, to review by reading and to say what it could not check that way. The brief names no
tool, not even to forbid one: naming a command is what sent a seat to it the night before. What was seen, on
the Grok seat only: the same day it lost a second run, on cache-internal#2, a pull request of a script and its
tests: no brief had sent it to a shell, the model went there by itself, and its tool ended the run when the
call needed an approval no headless run can give. Why that tool offers a shell under the reviewer's account
and not elsewhere is not known. Both files come from the same two commits, so whatever narrows one narrows the other. One path for
every pull request, large or small: there is no second way that runs only at a refusal. A compare that is not
answered with a 200, or a commit git cannot fetch: cannot run.

## What record.md holds

Its first line is `Repository: private` when GitHub says the repository is private, and `Repository: public` in
every other case. Then the pull request's reviews and its comments, every page, in one sequence oldest first, each
under its author's login (comments on lines of the diff are not read). A review or comment is kept only when it is
our own:
- its author is a GitHub user for whom `collaborators/LOGIN/permission` of that repository answers `admin` or
  `write`, asked once for each login in a run; or
- its author is a bot and it was written through a GitHub App whose owner is the table's "owner".
Everything else is left out: any other user, any other bot, an author GitHub no longer has. A bot is never asked
for a permission, and a user is always asked, also one who wrote through an App of ours: anyone can be handed an
App's user sign-in, so the App alone proves nothing about a person. This holds on every repository, private ones
too.

## How it ends

| exit | meaning | on GitHub |
| --- | --- | --- |
| 0 | approved | one approving review |
| 1 | findings | one comment review |
| 2 | refused: a bad name, a pull request that is not open, a head outside our repository | nothing |
| 3 | cannot run: no token, GitHub down, the reviewer failed, timed out, gave no verdict, or the head moved | nothing |

Any failure the table does not name (a checkout that fails, a brief that is not installed) is 3 as well.
Its one line on standard output says which. On 3 the reviewer's last error lines follow on standard error, so the
caller's markdown can tell "out of allowance" from "down".

## The second use: a story groomed

Decision: docs/ratify/2026-11-28-grooming-box-fixer-decides.md, rule 5: "The groomers are the advisor, GPT and Grok."
A reviewer's tool is signed in for its own box user alone, and this program is the one door to that user, so it is
also how a groomer of another company is handed a story.

`review REVIEWER groom`, run as root (the lane's `sudo -n`), with the packet on standard input.

- REVIEWER: a name in the table whose row has no "sign-in". A row with one is refused: its process would hold the
  lanes' Claude account while it reads text the caller chose.
- The packet: what rule 3 of the decision names, as one text: the box fixer's story as it wrote it, the facts it
  cites, the open backlog. It comes on standard input and the program opens no file for it. A root program that
  opened a path of the caller's would hand any file of root's back in the reviewer's answer.

What it does, in order:

1. Checks the names: exactly two, the second `groom`, the first a row of the table without a sign-in. Else refused.
2. Reads the packet from standard input. Nothing but white space, or more than 262144 bytes with every byte
   counted: refused.
3. Makes the folder as step 4 of a review does, with `brief.md`, the installed
   /opt/harness/review/brief-groom.md, and `story.md`, the packet byte for byte; and, for a reviewer the table
   names as a reader of the history, `history/` (below). Nothing else.
4. Runs ARGV there as step 5 of a review does: the row's user, its time limit, the same environment, no sign-in.
5. An exit that is not 0, the time limit, or nothing printed but white space: cannot run, with the reviewer's
   last error lines on standard error. Else it prints what the reviewer printed, unchanged, and nothing else,
   and ends 0. Refused or cannot run, standard output holds the program's one line, as in a review.
6. Removes the folder, whatever happened.

The history. The owner, Dec 5 2026: "I want the other groomers to have the same line of site as you as peers so
you need to give them our conversation data." and "Can't you just say "the files are here" and they know what
context is valid and search themselves." (docs/ratify/2026-12-05-dead-rules-and-stories.md, rule 3). The table
has `"history": {"readers": [NAME...], "paths": {AS: PATH, ...}}`: the reviewers that get it (GPT and Grok's
rows; no other row, so a row that only reviews never gets his conversation lines) and what it is: the advisor's
history folder (his own dated words and the company record as the peers may see it; what stands in it is the
advisor's to keep, markdown), the decision files and their index. For a reader, root copies each PATH into the
folder as `history/AS`: a regular file as it is; a folder with the regular files below it, at any depth. A link
is never followed and never copied, and nothing that is no regular file or folder is copied, so no file outside
the listed paths can ride in. That holds for every part of the way: each part of a listed PATH is opened from
the one before it, counted from the root, with no link followed (a link anywhere in a listed PATH: cannot
run), and below it every name is opened from its own open folder, never by a name put together again, and
what it is is asked of the opened thing; so a folder that the history's owner swaps for a link while the copy
runs is not entered. It fails closed: a listed PATH that is missing or cannot be read, or more than 16777216
bytes copied in all, counted as they are copied (a file that grows meanwhile is no way past it), and the run
cannot run (the one line names the path, or the size); the peers then get the same history or none. A run
with history says on standard error, before anything of the reviewer's,
`history: N files, newest <ISO>`, the time of the newest file copied, so a history nobody has kept is seen.
A review (the first use) never gets a history folder.

It reads no token, sends nothing to GitHub and saves nothing: the answer is the caller's to keep. It does not
judge the answer either. What each letter got and what follows is markdown, and the call is the box fixer's
(rule 1). The caller's text reaches the reviewer here, as a lane's own commits do in a review; what the reviewer's
user can read and do is the same in both uses. Exits: 0 answered, 2 refused, 3 cannot run.

## The third use: a lane reads what a pull request's reviewers kept private

On a public repository a reviewer posts, for a security finding, only that there is a flaw and in which file;
the detail goes below its `PRIVATE:` line into the store (step 9). The lane that must fix a finding ruled
"fix it" needs that detail (the Nov 25 file, rule 15: it fixes what is ruled, and only that), and no file a
lane can read may carry it: a brief is a record, committed to the records repository.

`review REPO PR private`, run as root (the lane's `sudo -n`). REPO and PR as for a review. It prints every
regular file of /var/lib/box/review/REPO/PR, in the order of their names, each under one line `== NAME` (NAME
is the reviewer and the head it reviewed), opened with no link followed; a link or a folder there is passed
over. When the store has no such folder, or no file in it: the one line `review: nothing private is kept
for REPO#PR`. Exit 0 in both cases; 2 for names that are not a repository and a pull request number; 3
(cannot run) when a file of the folder cannot be read, and then nothing of any file is printed. It does this
in the caller's own unit, with no unit of its own: the store's files are root's, and reading them needs none
of what a lane's unit withholds.

It reads no token, asks GitHub nothing, runs no reviewer, posts nothing and writes nothing. Any lane may ask
for any pull request: the lanes are one box user, and private here means not public. What it prints stays in
the asking lane's session and its transcript on the box, which no unit commits or posts; the lane puts none
of it on the pull request, into a commit message, a branch name, a report or a brief
(/opt/harness/review/round.md, step 5).

## What it never does

- It never prints, logs or passes on a token: not in ARGV, not in an error line, not in the folder.
- It never posts under an account other than REVIEWER's, and never more than one review a run.
- It never decides who reviews, in what order, or whether a round runs.
- Grooming a story, it never reads a token and never reaches GitHub.

## Seams for the tests

Honoured only when the program is not root: BOX_ROOT prefixes every file path, BOX_GITHUB_API is the API base,
BOX_GIT_BASE the base in front of OWNER/REPO.git, BOX_SYSTEMD_RUN the program started in place of systemd-run.
Not root and without BOX_SYSTEMD_RUN, the program does the work where it stands, with no unit: only root is
ever confined as above. Not root, the program also keeps its own user for ARGV and for
the folder, since only root can change user; the row's "user" must still be a name the machine knows. Not root,
git and ARGV are found on the PATH the program was given.

## The box settings it needs

In box/bootstrap, installed at the owner's console step: one user for each reviewer (rev-gpt, rev-grok, rev-gemini,
rev-claude), each with its own home under /var/lib/box/reviewers for its tool's sign-in (rev-claude signs in
nowhere: The table) and in no group but its own, except rev-gemini, which reads the Gemini key; one sudo rule,
shop as root for this program alone;
/etc/harness/reviewer-tokens and /var/lib/box/review, both root's and closed to everyone else.

## Public repositories: no outsider's text reaches a reviewer

On a public repository anyone can comment on a pull request. A model that read an outsider's comment could be
steered by it, and each reviewer has one box user and one home for every repository, private code and private
details included. So the reviewer's folder holds no outsider's text at all: the head must be in our own repository
(step 3), so the tree and the diff are our own commits, and `record.md` keeps our own accounts' text only.

Security findings (rule 17 of the owner's decision 2026-11-25-audit-reviewers-and-approvals, and the advisor's
reading of it, Nov 27): on a public repository the briefs send the details under the `PRIVATE:` line, so steps 7
and 9 keep them off the pull request; on a private repository, read only by our own accounts, the details go in
the review itself. The reviewer tells the two apart by `record.md`'s first line.

How the rounds of a review are run with this program, from the open pull request to the merge, is
box/review/round.md (installed /opt/harness/review/round.md); this file stays the program's.
