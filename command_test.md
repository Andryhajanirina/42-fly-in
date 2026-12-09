## COMMAND FOR BENCHMARK
```Python
for map in maps/{easy,medium,hard,challenger}/*.txt; do
    output=$(mktemp)
    start=$(date +%s)

    echo "=== $map ==="

    if timeout 60s make -s run ARGS="$map" > "$output"; then
        end=$(date +%s)
        turns=$(wc -l < "$output")
        echo "Status: OK"
        echo "Turns: $turns"
        echo "Time: $((end - start)) sec"
    else
        echo "Status: FAILED"
    fi

    rm -f "$output"
done
```