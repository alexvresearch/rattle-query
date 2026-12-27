#!/bin/sh
# Exercise stdin on the compiled program. The build itself reads a tar archive.
set -eu
cd "$(dirname "$0")/.."
. ./toolchain.sh
./run build-hourly | with_rattle sh -ec '
    cat > hourly
    chmod +x hourly
    ./hourly </dev/null > actual
    awk "NR > 1440 || \$0 != \"0\" { exit 1 } END { if (NR != 1440) exit 1 }" actual
    printf "1439\n2\n0\n2\n" | ./hourly > actual
    awk "{ print (NR == 1 || NR == 1440 ? 1 : (NR == 3 ? 2 : 0)) }" actual > expected
    test "$(wc -l <actual)" -eq 1440
    cmp expected actual
    for bad in "" -1 1440 9x 999999999999999999999; do
        if printf "0\n%s\n" "$bad" | ./hourly > actual 2> errors; then
            echo "accepted invalid hour" >&2
            exit 1
        fi
        test ! -s actual
        grep -q "pickup hour" errors
    done
    echo "ok hourly counts and rejected inputs"
'
