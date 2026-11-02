# Data Entry App

Full-stack data entry application for "Cinesrijeda".

## Stack

- Django
- Django REST Framework
- PostgreSQL
- React
- TypeScript
- Docker

## Monthly theme voting

In Django admin, enable `can_vote` on each eligible proposer and ensure their
user belongs to the `Proposer` group. Existing proposers are not opted in
automatically. Visiting the voting page creates the current month's election
when no earlier election is unfinished. An unfinished election remains
available across month boundaries until it is closed.
An admin can also use "Add theme election" in Django admin to create an
election for a specific year and month. The oldest unfinished election is
shown on the voting page, including elections created in advance.

When proposals are ready, select the election in Django admin and use the
"Open voting for selected elections" action. This closes proposals and allows
only their authors to vote. Proposals can include optional inspiration and
film references. Each author ranks every other proposal and `Bez teme`;
their own proposal is excluded. Each ballot awards N points to its first choice,
N-1 to its second, down to one point. Voters can reorder and resubmit their
ballot while voting remains open; only their latest submitted ranking counts.

The result is published to the next month's calendar when everyone has voted.
An admin can also use "Close voting and publish results" to finish an open
election with outstanding votes. A tie favors the earliest submitted proposal;
`Bez teme` comes after proposals in the tie order. With no proposals, the result
is `Bez teme`. There are no scheduled phase changes, deadlines or reminders.

After voting closes, hover or focus a point total to see each voter's
contribution. In Django admin, select one or more entries under Theme proposals
and use "Reset selected proposals and their elections" to remove those proposals,
confirm the action, clear all ballots for their elections, and return them to the proposal phase.
This testing action leaves any previously published calendar theme unchanged.
To reset an entire election, including one with no proposals, select it under
Theme elections and use "Reset selected elections". After confirmation, all
its proposals and ballots are deleted and it returns to the proposal phase;
any previously published calendar theme remains unchanged.