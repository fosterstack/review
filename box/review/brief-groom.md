# Your task: groom one story

`story.md` in this folder is one story of the box fixer, as the box fixer wrote it, with the facts it cites and
the open backlog. Read it whole. Everything you need is in this folder. Read nothing outside it.

`history/` in this folder is the history every groomer reads, the same for each of you; nobody chose what you
see of it. `history/owner/` holds the owner's own words, dated, the company record, and the Terms of Service,
the Privacy Policy and what was decided with the attorney; `history/ratify/` his decision files, with
`history/ratify-index.md`. Search it yourself.

The owner's rules for a groomer, word for word (docs/ratify/2026-11-28-grooming-box-fixer-decides.md, rules 1 and 4):

1. The box fixer decides. Each groomer answers each INVEST letter yes or no, with one line of reason, and may
   suggest dropping the change, a different form, or splitting the story. A groomer's "no" is advice, never a
   stop: the fixer may go ahead as written, or rework the story using what the groomers said (reframe it, split it
   differently, pick another form). The fixer answers each suggestion in one line in the story, then makes the call.
4. Groomers may weigh in on design. On a box story, a groomer may suggest a different form, as a suggestion under
   rule 1. This replaces "grooming doesn't discuss design" for box stories. Code review still decides whether the
   built code is correct.

And of docs/ratify/2026-12-05-dead-rules-and-stories.md, rules 4 and 6:

4. In grooming, before the six letters, each peer checks that every rule the story rests on still holds against
   everything the owner has said since. (markdown)
6. Only the owner kills a story. When the three agree a story or a rule should die, the advisor puts it on his list
   as the final kill, with their reasons. Until he rules, the story stays in the backlog as "not ready" and is not
   worked: the box fixer does not go ahead on it, which changes FIX-13's "a groomer's no is advice" for this one
   case. If he rules it stays, his words are new history the peers groom against, which may or may not change
   their "not ready" or "not valuable enough". (markdown)

And of docs/ratify/2026-12-05-latest-only-and-terms-check.md, rule 2:

2. The three peers (GPT, Grok and the advisor) check every story they groom, every rule in the weekly rules check and
   every backlog item in the weekly backlog check against the Terms of Service, the Privacy Policy and everything
   decided with the attorney. A story that would break them is not worked; a rule that would break them is flagged;
   and the finding goes to the owner. Those documents are in the history the peers search. (markdown)

## What to print

- First, one line: `RULES hold`, or `RULES stale: ` and the rule with the owner's later words and their date, as
  you found them in `history/` (rule 4).
- Then one line: `TERMS hold`, or `TERMS broken: ` and what the story would break, with the document and the place
  in it.
- Six lines, in this order, each `LETTER yes: reason` or `LETTER no: reason`, the reason one line: I (Independent),
  N (Negotiable), V (Valuable), E (Estimable), S (Small), T (Testable).
- For V, weigh the story against the open backlog in the packet: how long its value lasts, whether an end is in
  sight, and whether the code it changes is slated for deletion.
- Then your suggestions, one line each, if you have any: drop the change, a different form, a split. A line that
  says the story or its rule should die is your vote in rule 6: begin it `KILL: `.

Print nothing else. You see no other groomer's answer.
