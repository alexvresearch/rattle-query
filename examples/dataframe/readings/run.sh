#!/bin/sh
# The three peer repositories are optional inputs to this example only.
set -eu
main=${4-main.rt}
if [ "$#" -lt 3 ] || [ "$#" -gt 4 ]; then
    echo "Usage: $0 /path/to/rattle-dataframe /path/to/rattle-statistics /path/to/rattle-timezones [days.rt]" >&2
    exit 2
fi
frame=$(cd "$1" && pwd -P)
statistics=$(cd "$2" && pwd -P)
timezones=$(cd "$3" && pwd -P)
cd "$(dirname "$0")/../../.."
. "$frame/toolchain.sh"
. "$frame/crates.sh"
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
mkdir -p "$stage/peer" "$stage/statistics" "$stage/timezones"
cp -R src "$stage/"
cp -R "$statistics/src" "$stage/statistics/"
cp -R "$timezones/src" "$stage/timezones/"
cp examples/dataframe/adapter.rt examples/dataframe/readings/first.csv examples/dataframe/readings/second.csv "$stage/"
cp "examples/dataframe/readings/$main" "$stage/app.rt"
for name in crates.sh src $names; do
    if [ -d "$frame/$name/src" ]; then
        mkdir "$stage/peer/$name"
        cp -R "$frame/$name/src" "$stage/peer/$name/src"
    else
        cp -R "$frame/$name" "$stage/peer/"
    fi
done
COPYFILE_DISABLE=1 tar -cf - -C "$stage" src peer statistics timezones adapter.rt app.rt first.csv second.csv |
    with_rattle sh -ec '
        tar --no-same-owner --warning=no-unknown-keyword -xf -
        set -- build --unproved --crate-name app --output "$PWD/app" \
            --library-crates core,os,access,heap,global,alloc,std
        for dep in core os access heap global alloc std; do
            set -- "$@" "$dep=$RATTLE_HOME/lib/std/$dep/$dep.rti"
        done
        rattle "$@" $(cd peer && . ./crates.sh && links) \
            "query=$PWD/src/lib.rt,core,os,std" \
            "statistics=$PWD/statistics/src/lib.rt,core,os,std" \
            "timezones=$PWD/timezones/src/lib.rt,core,os,std" \
            "app=$PWD/app.rt,core,os,std,query,dataframe,statistics,timezones"
        exec timeout -k 3s 120s "$PWD/app"
    '
