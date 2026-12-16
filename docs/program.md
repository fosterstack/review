# review: one reviewer, one pull request, one GitHub review

This page says what the program `bin/review` does, step by step. The program runs one AI reviewer on one pull
request and posts what that reviewer said as one GitHub review, under that reviewer's own GitHub account. Who
reviews, in what order, how many rounds and what blocks a merge are decided elsewhere, by people and by written
process. This is code because an approval must be the reviewer's own verdict: a session that posted approvals
for others would hold every reviewer's token.

## The command

`review REVIEWER REPO PR KIND`, run as root. The tokens are root's alone. The reviewing model runs as that
reviewer's own user of the machine, which can read no token file and no other reviewer's sign-in. So nothing a
model can be talked into printing can carry a GitHub token, and no reviewer can post as another.

- REVIEWER: a name in the table (see "The table").
- REPO: a repository of the table's owner, lower-case letters, digits and dashes. PR: one to seven digits.
- KIND: first, follow-up or final. It chooses the brief, the file `brief-KIND.md` in the table's briefs folder,
  and nothing else.

It takes these four names, and after them at most the word `list`: `review REVIEWER REPO PR KIND list < FILE`.
With that word it reads standard input, never a path, at most 262,144 bytes, and writes it unread as `runner.md`
in the reviewer's folder: a text the caller made for the reviewer to read, such as the lists of what the pull
request's CI images already hold. An empty or longer input is refused. That is the one text of the caller's that
reaches the reviewer, as material to review; none reaches the pull request. Without the word standard input is
not read at all, so a caller's open input never makes a run wait. The program fetches no such list itself: that
would be more places on the internet for a root program.

## Where the work runs

The caller's root may be confined: started by sudo from a unit that keeps few capabilities and mounts the system
read-only, the program could not hand its folder to the reviewer's user or save a private part. So the program
does its work in a unit of its own:

1. Started, it checks what step 1 of its use checks, the names and the row, and refuses there. For the grooming
   use it also reads the packet and refuses one that is empty or too long (step 2 of that use), so a refused call
   starts no unit.
2. Then it starts itself once more, with the same names, as a transient unit of the system: `systemd-run --wait
   --collect --pipe --quiet`, with `MemoryMax=4G`, `RuntimeMaxSec=7200` (a backstop behind the row's own time
   limit: a unit that hangs is ended, and the caller reads cannot run), `PrivateTmp=yes` (the reviewer's folder,
   private parts included, lies in a /tmp of the unit's own that goes with the unit, so step 11 holds whatever
   happened) and each property the table lists under "unit" (for example a `PartOf=` that stops it with the
   rest of the installation). The unit has root's own powers and none of the caller's mounts. Standard output
   and error are the caller's, and the packet of the grooming use is handed to the unit on its standard input, so
   the packet, the one line and the reviewer's error lines pass unchanged. Nothing else of the caller reaches the
   unit: no environment and no word beyond the names.
3. Inside the unit the program finds the variable `REVIEW_UNIT` (set with `--setenv` at that start and by nothing
   else; its being there is what counts, not its value), does the work and ends with its code plus 10, whatever
   the end. The first program hands back that code less 10 for 10 to 13. Any other end of systemd-run means the
   unit did not do the work: the one line on standard output is `review: cannot run: the unit ended N`, exit 3.
   So a systemd-run that fails with 1 is never read as findings.

## The table

The program reads one file, `reviewers.json`, in the folder `review` beside the program's own folder: for a
program at `/opt/x/bin/review` that is `/opt/x/review/reviewers.json`. The place is fixed by where the program
is installed and by nothing a caller can say. Every other place the program reads or writes is named in it.
`example/reviewers.json` is a table with invented names. The table is read first, in every use, before a name is
checked: a table that is missing or cannot be read as JSON is cannot run, the one line `review: cannot run: the
table cannot be read`.

`{"owner": GITHUB ORGANISATION, "bots": [LOGIN...], "rules": [PATH...], "paths": {"tokens": FOLDER, "briefs":
FOLDER, "store": FOLDER, "rulings": PATH PATTERN, "alarm": PROGRAM}, "unit": [PROPERTY...], "reviewers": {"NAME":
{"user": MACHINE USER, "login": GITHUB LOGIN, "seconds": TIME LIMIT, "run": [ARGV...]}, ...}}`.

- The model, the read-only switch and the web-search-off switch are words of ARGV. The program never changes ARGV.
- "bots" are the logins of the organisation's own Apps' bots, the authors of its automated pull requests (see
  "What record.md holds"); a table without it names none.
- "login" is the seat's own GitHub account (two seats of one account carry the same): the rows' logins are the
  whole list of reviewers for step 10's clearing, and a row without one is cleared by nobody and clears nothing.
- "paths": "tokens" is the folder of the token files, one for each reviewer; "briefs" the folder of the brief
  files; "store" the folder where private parts are kept (step 9); "rulings" the path of a pull request's
  rulings file, with `REPO` and `PR` standing for the two names (step 4), left out when there is none; "alarm" a
  program told whether a reviewer worked (step 5), left out when there is none. All are absolute paths: a
  "tokens", "briefs" or "store" that is missing, or any of the five that does not begin with `/`, is cannot run,
  the one line naming the key, before anything else is read. The same holds for every PATH of "rules" and of the
  history's "paths": one that does not begin with `/` is cannot run, the line naming that path.
- "unit": properties added to the unit of "Where the work runs"; left out, none.

A row may also have `"sign-in": {"env": NAME, "file": PATH}`: a file of root's that holds the tool's sign-in, handed
to that reviewer alone as the environment variable NAME (steps 2 and 5). The file is read at each run, so a
changed sign-in is followed with no restart. While it runs, that reviewer's process holds what the file holds.

## What it does, in order

1. Checks the names. Not exactly four, a name that fails, or a reviewer not in the table: refused.
2. Reads the reviewer's token, the file REVIEWER in the tokens folder, without the white space around it. A row
   with a "token" key reads the file of that name instead: one reviewer on a second model uses the first's token.
   Unreadable or empty: cannot run. A row with a sign-in: its file is read the same way, with the same answer.
3. Reads the pull request from GitHub with that token (`Authorization: Bearer`). Any answer but a 200, here or
   in a later step: cannot run. Not open: refused. Its head in another repository than its base: refused (no
   outside code is reviewed).
4. Makes a new folder under the temporary folder, the reviewer's user's and closed to every other user, with
   exactly eight things in it (nine with `runner.md`, when the call has the word `list`):
   - `repo`, a git work tree of OWNER/REPO.git with HEAD at the head commit;
   - `diff.patch`, the pull request's changes as git prints them, and `deleted.patch`, the old text of the files
     it deletes whole (see "The diff is git's");
   - `record.md` (see "What record.md holds");
   - `brief.md`, the brief for KIND;
   - `private.md`, the private parts saved for this pull request by earlier runs, oldest first, each under its
     file's name (empty when there are none);
   - `rulings.md`: for the kinds follow-up and final the bytes of the pull request's rulings file (the table's
     "rulings" path), when that is a regular file of at most 1 MiB, opened from the root with no link followed;
     and else, and always for the kind first, an empty file. A round-1 reviewer sees no other reviewer's
     findings. A later reviewer needs the rulings: on a public repository the pull request shows only what was
     ruled to be fixed, so without them a reviewer cannot know a finding was ruled against and raises it again.
     Nothing of it is posted by this program;
   - `rules`, a folder with a copy of each PATH of the table's "rules" under its last name, a file or a whole
     folder.
   The folder stays root's until everything in it is the reviewer's user's; it is handed over last.
5. Runs ARGV in that folder as the row's user, with that user's groups, with no input, under the row's time
   limit. Its environment is HOME (that user's home), USER and LOGNAME (its name), the program's PATH, the
   row's sign-in under its NAME when it has one, and nothing else. The sign-in goes nowhere else: not into ARGV,
   the folder, a message or the record. As root the program's PATH is fixed, /usr/local/bin:/usr/bin:/bin,
   whatever the caller's was: git and ARGV are found there. What it prints is the review.
   When the tool has ended and the table names an alarm program, the program tells it whether that reviewer
   worked: `ALARM reviewer USER up` when the tool ended with exit 0, whatever it printed (a refusal and a
   findings verdict are a live reviewer); `... down` when the tool could not be started, ended with any other
   exit, or ran past its time limit. One call, at most 20 seconds, with nothing of its output kept; whatever
   becomes of it (missing, failing, still running at its limit) the run goes on exactly as without it. Nothing
   else the program stops on is a sign of the reviewer, and sends nothing: GitHub's answers, a token or sign-in
   that is missing, a pull request closed meanwhile, the history of a grooming. The grooming use does the same
   at its step 4.
6. Never passes a sign-in on. For a row with a sign-in, before anything the reviewer printed or its error text
   is read, saved, relayed or posted: if the sign-in's value stands anywhere in either, however the reviewer
   ended (a verdict, none, an exit that is not 0, or the time limit), the run is cannot run with the one line
   `REVIEWER printed its sign-in`, and nothing of either reaches GitHub, the saved record or the caller. A
   model talked into printing its environment would otherwise have its account's token posted for it.
   Then it finds the verdict. Lines are read without their trailing white space. The last line that is not
   empty must be `VERDICT: APPROVE` or `VERDICT: FINDINGS`. Anything else, an exit that is not 0, or the time
   limit: cannot run.
7. Splits the review at the first line that is exactly `PRIVATE:`. The public part is what stands above it, the
   private part what stands between it and the verdict line. No public text: cannot run (the brief asks the
   reviewer to say above the line that it found a security flaw).
   The public part begins after the last line above the split that is exactly `REVIEW:` (the brief asks for that
   line). What stands before it is the reviewer's working text and is dropped: never posted, never saved. A
   reviewer's tool may print every sentence its model writes during the run, and on a public repository such
   sentences about a flaw would be its details in the open. No such line above the split: cannot run, and
   nothing is posted. An exact `REVIEW:` line below the split: cannot run either, with nothing posted and nothing
   saved: it means a draft with a split line of its own stood in the working text and the reviewer began again,
   so the first split is the draft's and what stands above it is not the review. This ends the working
   text, nothing more: after the line the split alone keeps a detail private.
   On a public repository the split is wider, because there a slip in the line's form would post a flaw's details
   for everyone: the split line is the first line that begins with `private:` once everything but its letters a
   to z and its colons is taken out, colons in front are dropped, and upper and lower case count the same. So
   `**PRIVATE:**`, `1. PRIVATE:`, `(private:)`, `: PRIVATE:`, a line indented by spaces or a tab, and
   `PRIVATE: more text` all split; `The word PRIVATE: in a line` does not. A letter of another alphabet is taken
   out like any sign. A split line that is not exactly `PRIVATE:` is kept, whole, as the first line of the
   private part. On a private repository only the exact line splits.
8. Reads the pull request again. Not open any more, or a head that moved since step 3: cannot run.
9. Saves a private part that is not empty as REPO/PR/REVIEWER-HEAD12.md in the store, making the two folders when
   they are missing. Only root can write there, at every level of the path. It is never posted.
10. Posts one review on that exact head commit, under the reviewer's account: an approval for APPROVE, a request
    for changes for FINDINGS (GitHub's "changes requested": the pull request shows it, and GitHub refuses the merge
    while it stands). Its text is the public part, without the verdict line. A post GitHub does not take is not
    tried again: cannot run.
    Only a reviewer clears a request for changes. A `follow-up` or `final` run that approves first dismisses every
    review that is still a request for changes of one of the table's reviewers (its logins), among the reviews
    listed for record.md at step 4 (so never one that came while the reviewer ran), with a message naming the
    seat, and then posts its approval. Every one, also a request behind a newer review of the same author: one
    left behind would stand for ever, and dismissing one its author's later approval replaced harms nothing. It
    never dismisses its own account's request (its approval replaces that), or anyone's whose login is not in
    the table.
    A dismissal GitHub refuses is cannot run, with no approval posted; the next run clears what still stands. A
    `first` run and a run with findings dismiss nothing.
11. Removes the folder, whatever happened.

## The diff is git's

`diff.patch` is made in the folder, not asked of GitHub. The program asks GitHub one question, the merge base of
the pull request's head and its base branch (`/compare/BASE...HEAD`, the base by its name), fetches that commit
and the head into `repo` (one fetch, each at depth 1) and writes what `git diff -D MERGEBASE HEAD` prints. Why:
GitHub refuses its own diff of a pull request over 20,000 lines or 300 files (answer 406), and a pull request
that deletes tens of thousands of lines must still be reviewable. `-D`: a file deleted whole is its header
alone, or no reviewer could hold the diff. The old text is a file of its own, `deleted.patch`: what `git diff
--diff-filter=D MERGEBASE HEAD` prints, the whole deletions and nothing else, empty when there is none; a brief
tells a reviewer to search it and never to read it whole. It is a file and not a command because a reviewer can
only do what the table's `run` gives it, and some reviewers' tools run no command. So every brief keeps to this:
what a reviewer needs is a file in its folder that a read tool opens; a brief never names a command, and it
tells the reviewer that nothing in the folder can be run, to review by reading and to say what it could not
check that way. Both files come from the same two commits, so whatever narrows one narrows the other. One path
for every pull request, large or small: there is no second way that runs only at a refusal. A compare that is
not answered with a 200, or a commit git cannot fetch: cannot run.

## What record.md holds

Its first line is `Repository: private` when GitHub says the repository is private, and `Repository: public` in
every other case. Then the pull request's own title and body, under its author's login and the time it was opened
(a null or empty body: the title alone). Then the pull request's reviews and its comments, every page, in one
sequence oldest first, each under its author's login (comments on lines of the diff are not read). Each of these
is kept only when it is the organisation's own:
- its author is a GitHub user for whom `collaborators/LOGIN/permission` of that repository answers `admin` or
  `write`, asked once for each login in a run; or
- a review or comment: its author is a bot and it was written through a GitHub App whose owner is the table's
  "owner"; or
- the pull request's own text: its author is a bot whose login stands in the table's "bots". GitHub's answer for
  a pull request does not name the App that opened it, and a bot's login belongs to one App alone, so the table
  names them.
Everything else is left out: any other user, any other bot (a dependency bot's pull request has no text of its
own in the record), an author GitHub no longer has. A bot is never asked for a permission, and a user is always
asked, also one who wrote through an App of the organisation: anyone can be handed an App's user sign-in, so the
App alone proves nothing about a person. This holds on every repository, private ones too.

Round 1 is blind: on a `first` run, of the organisation's own only a bot's and an admin's words are kept, and
`private.md` is empty. A reviewer's account is no admin, so no reviewer's text of an earlier seat or an earlier
round reaches a round-1 reviewer through the program.

## How it ends

| exit | meaning | on GitHub |
| --- | --- | --- |
| 0 | approved | one approving review |
| 1 | findings | one review that requests changes |
| 2 | refused: a bad name, a pull request that is not open, a head outside the repository | nothing |
| 3 | cannot run: no token, GitHub down, the reviewer failed, timed out, gave no verdict, or the head moved | nothing |

Any failure the table does not name (a checkout that fails, a brief that is missing) is 3 as well. Its one line
on standard output says which. On 3 the reviewer's last error lines follow on standard error, so the caller can
tell "out of allowance" from "down".

## The second use: a text read by a reviewer of another company

A reviewer's tool is signed in for its own user alone, and this program is the one door to that user, so it is
also how a reviewer is handed a text to answer that is no pull request, such as a plan to judge before it is
built.

`review REVIEWER groom`, run as root, with the packet on standard input.

- REVIEWER: a name in the table whose row has no "sign-in". A row with one is refused: its process would hold
  that sign-in while it reads text the caller chose.
- The packet: one text. It comes on standard input and the program opens no file for it. A root program that
  opened a path of the caller's would hand any file of root's back in the reviewer's answer.

What it does, in order:

1. Checks the names: exactly two, the second `groom`, the first a row of the table without a sign-in. Else refused.
2. Reads the packet from standard input. Nothing but white space, or more than 262144 bytes with every byte
   counted: refused.
3. Makes the folder as step 4 of a review does, with `brief.md`, the file `brief-groom.md` of the briefs folder,
   and `story.md`, the packet byte for byte; and, for a reviewer the table names as a reader of the history,
   `history/` (below). Nothing else.
4. Runs ARGV there as step 5 of a review does: the row's user, its time limit, the same environment, no sign-in.
5. An exit that is not 0, the time limit, or nothing printed but white space: cannot run, with the reviewer's
   last error lines on standard error. Else it prints what the reviewer printed, unchanged, and nothing else,
   and ends 0. Refused or cannot run, standard output holds the program's one line, as in a review.
6. Removes the folder, whatever happened.

The history. The table may have `"history": {"readers": [NAME...], "paths": {AS: PATH, ...}}`: the reviewers
that get background files with the packet, and what those are. For a reader, root copies each PATH into the
folder as `history/AS`: a regular file as it is; a folder with the regular files below it, at any depth. A link
is never followed and never copied, and nothing that is no regular file or folder is copied, so no file outside
the listed paths can ride in. That holds for every part of the way: each part of a listed PATH is opened from
the one before it, counted from the root, with no link followed (a link anywhere in a listed PATH: cannot
run), and below it every name is opened from its own open folder, never by a name put together again, and
what it is is asked of the opened thing; so a folder that its owner swaps for a link while the copy runs is not
entered. It fails closed: a listed PATH that is missing or cannot be read, or more than 16777216 bytes copied
in all, counted as they are copied (a file that grows meanwhile is no way past it), and the run cannot run (the
one line names the path, or the size); the readers then get the same history or none. A run with history says
on standard error, before anything of the reviewer's, `history: N files, newest <ISO>`, the time of the newest
file copied, so a history nobody has kept is seen. A review (the first use) never gets a history folder.

It reads no token, sends nothing to GitHub and saves nothing: the answer is the caller's to keep. It does not
judge the answer either. The caller's text reaches the reviewer here, as a pull request's own commits do in a
review; what the reviewer's user can read and do is the same in both uses. Exits: 0 answered, 2 refused, 3
cannot run.

## The third use: reading what a pull request's reviewers kept private

On a public repository a reviewer posts, for a security finding, only that there is a flaw (not the file: where
it is tells a reader where to look); the detail goes below its `PRIVATE:` line into the store (step 9). Whoever
must fix the finding needs that detail.

`review REPO PR private`, run as root. REPO and PR as for a review. It prints every regular file of REPO/PR in
the store, in the order of their names, each under one line `== NAME` (NAME is the reviewer and the head it
reviewed), opened with no link followed; a link or a folder there is passed over. When the store has no such
folder, or no file in it: the one line `review: nothing private is kept for REPO#PR`. Exit 0 in both cases; 2
for names that are not a repository and a pull request number; 3 (cannot run) when a file of the folder cannot
be read, and then nothing of any file is printed. It does this where it stands, with no unit of its own: the
store's files are root's, and reading them needs nothing a confined caller lacks.

It reads no token, asks GitHub nothing, runs no reviewer, posts nothing and writes nothing. What it prints is
the caller's to keep off the pull request, commit messages, branch names and reports.

## What it never does

- It never prints, logs or passes on a token: not in ARGV, not in an error line, not in the folder.
- It never posts under an account other than REVIEWER's, and never more than one review a run. What it dismisses
  is a request for changes of another of the table's reviewers, when it approves (step 10): nothing else.
- It never decides who reviews, in what order, or whether a round runs.
- In its second use it never reads a token and never reaches GitHub.

## Seams for the tests

Honoured only when the program is not root: REVIEW_TABLE names the table file, REVIEW_GITHUB_API is the API
base, REVIEW_GIT_BASE the base in front of OWNER/REPO.git, REVIEW_SYSTEMD_RUN the program started in place of
systemd-run. Not root and without REVIEW_SYSTEMD_RUN, the program does the work where it stands, with no unit:
only root is ever confined as above. Not root, the program also keeps its own user for ARGV and for the folder,
since only root can change user; the row's "user" must still be a name the machine knows. Not root, git and ARGV
are found on the PATH the program was given, and the temporary folder is the one the environment names.

## What an installation needs

One user of the machine for each reviewer, each with its own home for its tool's sign-in and in no group but its
own; one way for the caller to run this program as root and nothing else as root; the tokens folder and the
store, both root's and closed to everyone else.

## Public repositories: no outsider's text reaches a reviewer

On a public repository anyone can comment on a pull request. A model that read an outsider's comment could be
steered by it, and each reviewer has one user and one home for every repository, private code and private
details included. So the reviewer's folder holds no outsider's text at all: the head must be in the
organisation's own repository (step 3), so the tree and the diff are its own commits, and `record.md` keeps its
own accounts' text only.

Security findings: on a public repository the briefs send the details under the `PRIVATE:` line, so steps 7 and
9 keep them off the pull request; on a private repository, read only by the organisation's own accounts, the
details go in the review itself. The reviewer tells the two apart by `record.md`'s first line.
