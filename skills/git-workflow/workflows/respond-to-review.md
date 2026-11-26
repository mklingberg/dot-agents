# Workflow — Respond to review comments

<objective>
Turn open reviewer comments on a PR into drafted replies, posted only after the user approves the exact text. Replies only — no code changes, no thread resolution.
</objective>

<rules>
- **Published as the user.** Replies appear under the user's name. Senior-dev register, short, correct, concrete; no apologies unless something was actually broken; no filler praise ("Great catch!", "Absolutely!").
- **Never resolve threads.** Resolution tells the reviewer the point is settled — that call belongs to the user. Reply only.
- **Reply, don't fix.** When a comment asks for a code change, report what the reviewer wants and stop. Making the change is a separate, explicit task; pushing to a branch mid-review is worse than answering slowly.
- **Reply in the language of the comment.** Swedish comment → Swedish reply, regardless of the language used with the user.
- **Never post without approval** of the exact text and target (PR, thread).
</rules>

## Flow

1. **Research fetches the threads** in the fixed shape: verbatim text, thread id, parentCommentId, file/line. System and bot threads and settled threads (`fixed`, `wontFix`, `closed`) are already excluded. Nothing left → say so and stop; do not manufacture work.
2. **Main reads the code** at the commented line in the local checkout (or via Explore). A reply written without looking at the code is a guess.
   Threads without file context: read the PR body and diff summary.
3. **Main classifies and drafts.**

   | Kind | Response |
   |---|---|
   | Question about intent or approach | Answer it directly |
   | Suggestion you agree with | Say so, state what will change — but do **not** make the change |
   | Suggestion you disagree with | State the reason concretely; disagreement is normal in review |
   | Already addressed in a later commit | Point at the commit |
   | Out of scope for this PR | Say so and where it belongs |

   Drafting rules:
   - Short: one to three sentences answers most threads.
   - Concrete over hedged: name the file, the commit, the reason.
   - "Missed that, fixed in `abc1234`" is fine; "Sorry for the confusion!" on a neutral question is not.
   - Dry humour where it lands naturally; never at the reviewer's expense.
4. **Present all drafts together:**

   ```
   Thread 617735 — Sofia L. — PaymentService.cs:412
     > Behålla som standard? Känns som att det borde vara opt-in.
     Draft reply (Swedish):
     Håller med, opt-in är rimligare. Ändrar defaultvärdet till false.
   ```

   Ask: post all / edit one / skip one.
5. **Publish posts** the approved replies verbatim, handoff block per `delegate-subagents` → `references/publish-handoff.md` (`user approved: post replies on PR <id>`, one text block per thread, parentCommentId in Context). `parentCommentId` is the comment being answered — normally the thread's opening comment. No status changes.
6. **Report** each thread, the reply posted and its comment id; skipped threads and why. If a reply promised a code change, state plainly that it has not been made yet.

<success_criteria>
- [ ] Code at the referenced line read before drafting
- [ ] Each reply in the language of the comment it answers
- [ ] No unwarranted apology or filler praise
- [ ] Every reply approved before posting
- [ ] No thread status changed, no code modified
</success_criteria>
