"""What there is in a run, which states it can have and which change is allowed. The only place that says so: the database takes its
allowed values and changes from here, `status`, the blocks, Obeya, the manual and the map take their words from here."""

# thing (table): state -> (what it means, states it may change into)
STATES = dict(
    runs=dict(OPEN=('work goes on', 'PAUSED CLOSED'), PAUSED=('the owner paused it, not finished', 'OPEN'), CLOSED=('finished, reviewed and complete', '')),
    tasks=dict(OPEN=('admitted, not finished', 'DONE REPLACED'), DONE=('joined, it counts', 'OPEN OUTDATED DONE'), OUTDATED=('finished, but something it was built on changed', 'DONE OPEN'), REPLACED=('other tasks took it over, or the owner took it out', '')),
    attempts=dict(RUNNING=('a helper works on it', 'RETURNED LOST'), RETURNED=('the result is back, not checked', 'ACCEPTED REJECTED'), REJECTED=('checked and not good, or built on something old', ''),
                  ACCEPTED=('a fresh helper checked it and said PASS', 'JOINED REJECTED'), JOINED=('counted into the run', 'REJECTED'), LOST=('no result came back', '')),
    items=dict(OPEN=('not settled', 'DONE DEFERRED DECLINED'), DONE=('settled by a finished task', 'OPEN'), DEFERRED=('left for later, with an owner and a place', ''), DECLINED=('the owner said no', '')),
    claims=dict(OPEN=('nobody has shown it', 'VERIFIED PARTIAL NOT_APPLICABLE'), VERIFIED=('shown for everything it names', 'OPEN'), PARTIAL=('shown for a part, the reason says which', 'OPEN'), NOT_APPLICABLE=('does not apply, the reason says why', '')),
    jobs=dict(RUNNING=('runs outside', 'ENDED STOPPED'), ENDED=('ended by itself', ''), STOPPED=('was stopped', '')),
    waits=dict(OPEN=('holds its task', 'CLOSED'), CLOSED=('over', '')),
    andon=dict(OPEN=('something is wrong, the cause is wanted', 'CLOSED'), CLOSED=('cause found and repaired', '')),
    compactions=dict(OWED=('an audit-state is still owed', 'JOINED'), JOINED=('a helper compared the record with what is there', '')),
    effects=dict(INTENT=('announced, not known to have happened', 'DONE FAILED UNKNOWN'), UNKNOWN=('may have happened: look, never repeat blindly', 'DONE FAILED UNKNOWN'), DONE=('happened, with proof', 'REVERTED'),
                 FAILED=('did not happen as meant, with proof. Once more FAILED when a fresh helper saw that nothing happened', 'REVERTED FAILED'), REVERTED=('taken back, a fresh helper saw the old state', '')))

# what a judgement can be. NONVERDICT (could not judge) accepts nothing, holds nothing against the work and takes no FAIL away
VERDICTS = dict(PASS='shown good', FAIL='shown bad', NONVERDICT='not judged')

# where a line of `status` stands
BUCKETS = dict(ready='can go on now', running='is being worked on', waiting='waits for the owner or for something outside', blocked='waits for other work of this run', open='has to be settled before the end',
               optional='may stay undone', unrecorded='helpers that nobody recorded', owed='an audit-state is owed', done='finished')

COMMANDS = dict(
    open='begin a run, or take one over', task='admit a task: result, checker, consumer and room are known', start='a helper begins an attempt', accept='a fresh helper said PASS', reject='a fresh helper said FAIL', join='count an accepted attempt',
    lost='an attempt never came back', confirm='finished work still holds after a change', reopen='finished work must be done again', andon='something is wrong: stop here and find the cause', replace='other tasks take a wrong one over',
    wait='a question, an outside wait or a blocker of one task', helper='record a helper that is no worker and no checker', resume='join the answer of the audit-state helper', grant='what the owner allowed or forbade, in the owner\'s words',
    may='ask whether something is allowed', revoke='a permission ends', item='an instruction, a decision, a finding or what remains', claim='a claim that has to be shown', round='a review of the plan, a part or the whole', job='a long job outside',
    effect='announce an outside effect before it happens', handoff='hand over when nothing can go on here', here='the run goes on in another worktree', plan='the longest chain and what is ready', pause='the owner wants to stop now', close='finish, only if nothing is open',
    status='what now? the one answer', export='write the copies again', verify='check the database', restore='take the last good copy') | {
    'return': 'the helper is back with a result', 'continue': 'go on after a pause', 'andon-close': 'cause found, repaired', 'wait-probe': 'look again later', 'wait-close': 'the wait is over', 'item-close': 'settle an item', 'claim-close': 'say how far a claim is shown',
    'job-look': 'look at a job', 'job-end': 'a job is over', 'effect-end': 'say what happened, with proof'}


# which command makes which change, the way through a run, and where a question is answered. For the manual, the map and the reader; the engine itself does not read these three
TRANSITIONS = dict(open='runs:OPEN', pause='runs:PAUSED', close='runs:CLOSED', task='tasks:OPEN', join='attempts:JOINED|tasks:DONE', confirm='tasks:DONE', reopen='tasks:OPEN', replace='tasks:REPLACED', start='attempts:RUNNING', accept='attempts:ACCEPTED', reject='attempts:REJECTED', lost='attempts:LOST',
                   andon='andon:OPEN', wait='waits:OPEN', item='items:OPEN', claim='claims:OPEN', job='jobs:RUNNING', effect='effects:INTENT', resume='compactions:JOINED') | {
    'continue': 'runs:OPEN', 'return': 'attempts:RETURNED', 'andon-close': 'andon:CLOSED', 'wait-close': 'waits:CLOSED', 'item-close': 'items:DONE DEFERRED DECLINED', 'claim-close': 'claims:VERIFIED PARTIAL NOT_APPLICABLE', 'job-end': 'jobs:ENDED STOPPED', 'effect-end': 'effects:DONE FAILED UNKNOWN REVERTED'}
GOLDEN_PATH = 'open task status start return accept join round close'.split()
WHERE_TO_LOOK = dict(commands='references/engine.md', states='scripts/engine/model.py', work='references/child-agents.md', plan='references/plan-lifecycle.md', visible='references/transcript-contract.md', andon='templates/PROTOCOL.md', recovery='references/continuity.md', routes='references/routing.md', release='references/repo-state-comparison.md', window='references/obeya.md')


def allowed(thing): return "check(status in('" + "','".join(STATES[thing]) + "'))"


def may_change(thing, was, to): return to in STATES[thing].get(was, ('', ''))[1].split()


class Line(str):
    """A line of `status`: text for people, with what it is about beside it."""
    def __new__(cls, thing, id, state, text): x = super().__new__(cls, text); x.thing, x.id, x.state = thing, id, state; return x


def entries(v): return [dict(bucket=k, thing=getattr(x, 'thing', 'helper'), id=getattr(x, 'id', str(x)), state=getattr(x, 'state', ''), text=str(x)) for k in BUCKETS for x in v[k]]
