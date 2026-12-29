module scan_dut(input wire clk, rst_n, scan_en, scan_in, input wire [1:0] pi, output wire scan_out, output wire [3:0] state);
  reg [3:0] q;
  wire [3:0] d;
  assign scan_out = q[3];
  assign state = q;
  wire q0 = q[0];
  wire q1 = q[1];
  wire q2 = q[2];
  wire q3 = q[3];
  wire a = pi[0];
  wire b = pi[1];
  wire n0 = q0 ^ a;
  wire n1 = q1 & b;
  wire n2 = n0 | n1;
  wire n3 = q2 & q3;
  wire n4 = n2 ^ n3;
  wire n5 = ~q1;
  wire n6 = n5 & a;
  wire n7 = q3 | n6;
  wire n8 = q2 ^ b;
  wire n9 = n7 & n8;
  wire n10 = n4 | n9;
  wire n11 = n1 ^ n3;
  assign d[0] = n2;
  assign d[1] = n4;
  assign d[2] = n9;
  assign d[3] = n10;
  always @(posedge clk or negedge rst_n) begin
    if (!rst_n) q <= 0;
    else if (scan_en) q <= {q[2:0], scan_in};
    else q <= d;
  end
endmodule
