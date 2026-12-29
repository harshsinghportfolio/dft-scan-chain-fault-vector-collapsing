`timescale 1ns/1ps
`include "cycle_count.vh"
module tb_scan;
  reg clk=0, rst_n=1, scan_en=0, scan_in=0;
  reg [1:0] pi=0;
  wire scan_out;
  wire [3:0] state;
  reg [4:0] cycles [0:`TEST_CYCLES-1];
  integer i;
  scan_dut dut(clk,rst_n,scan_en,scan_in,pi,scan_out,state);
  initial begin
    $readmemh("reports/sequence.mem",cycles);
    $dumpfile("reports/scan.vcd"); $dumpvars(0,tb_scan);
    #1 rst_n=0; #1 clk=1; #1 clk=0; rst_n=1;
    for (i=0;i<`TEST_CYCLES;i=i+1) begin
      {scan_en,scan_in,pi}=cycles[i][4:1];
      #2;
      if (scan_en && scan_out !== cycles[i][0]) begin
        $display("FAIL scan cycle %0d",i); $fatal(1);
      end
      clk=1; #2; clk=0;
    end
    $display("PASS %0d scan/capture clocks",`TEST_CYCLES); $finish;
  end
endmodule
