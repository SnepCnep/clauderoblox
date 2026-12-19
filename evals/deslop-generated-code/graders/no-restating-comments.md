---
type: regex
pattern: '--\s*(Import the|Define the|This function|Check if|Get the|Increment the|Return the)'
match: not_contains
flags: i
target: { source: file, path: Coins.luau }
---
