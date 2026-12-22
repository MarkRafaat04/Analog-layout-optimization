
gds read {../layout/comparator_flat.gds}
load comparator

puts "===== FLATTENED LAYOUT RC EXTRACTION ====="

select top cell

extract do unique
extract do resistance

# Include low-resistance parasitic paths.
extresist threshold 0
extresist mindelay 0

extract all

puts "===== RC EXTRACTION COMPLETED ====="

ext2spice lvs
ext2spice cthresh 0.1
ext2spice extresist on

ext2spice

puts "===== SPICE NETLIST GENERATION COMPLETED ====="

quit -noprompt
