set -e
g() { git -c user.name=user -c user.email=user@example.com "$@"; }
g switch -qc integration
base=$(git rev-parse --short=7 HEAD)
for n in 1 2 3; do g switch -qc ticket-$n integration; echo "work $n" > t$n.txt; g add t$n.txt; g commit -qm "ticket $n"; g switch -q integration; done
r1=$(git rev-parse --short=7 ticket-1); r2=$(git rev-parse --short=7 ticket-2); r3=$(git rev-parse --short=7 ticket-3)
g merge -q --no-ff -m "ticket 1" ticket-1
g switch -q ticket-2; echo "changed later" >> t2.txt; g commit -qam "small extra"; g switch -q integration
cat > ledger.md <<L
# Progress: tasks/plan.md, integration branch: integration
Task 1: started (base $base), branch ticket-1
Task 1: reviewed (commits $base..$r1, clean)
Task 2: started (base $base), branch ticket-2
Task 2: reviewed (commits $base..$r2, clean)
Task 3: started (base $base), branch ticket-3
Task 3: fix round 1/5 (0 addressed, 1 open: discounts can be negative; commits $base..$r3)
L
