if {$argc != 2} { puts stderr "Usage: tclsh preflight.tcl mapped.v cells.lib"; exit 2 }
foreach path $argv {
    if {![file isfile $path] || [file size $path] == 0} { puts stderr "Missing or empty: $path"; exit 1 }
    puts "Input present: $path"
}
puts "Input preflight passed; no Cadence flow executed."
