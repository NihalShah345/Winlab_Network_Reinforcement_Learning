#!/bin/bash

# Check usage
if [ "$#" -lt 2 ]; then
    echo "Usage: $0 <node1> <node2> ... -- <command>"
    exit 1
fi

# Extract node names before "--"
for i in "$@"; do
    if [ "$i" == "--" ]; then
        break
    fi
    NODE_ARGS+=("$i")
    shift
done

# Skip past the "--"
shift

# Remaining is the command to run
REMOTE_COMMAND="$*"

# Run on each node
for NODE in "${NODE_ARGS[@]}"; do
    echo "Running on $NODE..."
    ssh root@"$NODE" -t "cd /grdvbs2rx/apps && $REMOTE_COMMAND > grdvbs2_res_${NODE} 2>&1"
done
