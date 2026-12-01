// Formal Verification Wrapper & Assertions for fifo_sync (SymbiYosys + Yosys compatible).
// REFEREE FILE — STRICTLY READ-ONLY TO AI AGENTS.
//
// Every safety assertion is paired with companion `cover(...)` witnesses so no invariant
// can silently pass vacuously.

`timescale 1ns/1ps

module fifo_sync_formal #(
    parameter int DATA_WIDTH  = 8,
    parameter int DEPTH       = 8,
    parameter int COUNT_WIDTH = $clog2(DEPTH) + 1
) (
    input  logic                   clk,
    input  logic                   rst_n,
    input  logic                   push,
    input  logic [DATA_WIDTH-1:0]  wdata,
    input  logic                   pop,
    output logic [DATA_WIDTH-1:0]  rdata,
    output logic                   full,
    output logic                   empty,
    output logic [COUNT_WIDTH-1:0] count
);

    fifo_sync #(
        .DATA_WIDTH(DATA_WIDTH),
        .DEPTH(DEPTH)
    ) u_dut (
        .clk   (clk),
        .rst_n (rst_n),
        .push  (push),
        .wdata (wdata),
        .pop   (pop),
        .rdata (rdata),
        .full  (full),
        .empty (empty),
        .count (count)
    );

`ifdef FORMAL
    logic f_past_valid;
    initial f_past_valid = 1'b0;

    // Independent formal reference shadow pointers to verify pointer/count consistency
    // and strict FIFO ordering without relying on DUT internals.
    localparam int ADDR_WIDTH = $clog2(DEPTH);
    logic [ADDR_WIDTH:0] f_waddr;
    logic [ADDR_WIDTH:0] f_raddr;
    logic [COUNT_WIDTH-1:0] f_count;
    assign f_count = f_waddr - f_raddr;

    // Arbitrary symbolic tracking item (two-slot formal scoreboard technique)
    (* anyconst *) logic [ADDR_WIDTH:0]  f_const_addr;
    (* anyconst *) logic [DATA_WIDTH-1:0] f_const_data;
    logic f_const_written;

    wire f_do_push = push && !full;
    wire f_do_pop  = pop  && !empty;

    // Start from reset on cycle 0 (minimal assumption — never over-constrain stimulus).
    initial assume (!rst_n);

    always @(posedge clk) begin
        f_past_valid <= 1'b1;

        if (!rst_n) begin
            f_waddr         <= '0;
            f_raddr         <= '0;
            f_const_written <= 1'b0;
        end else begin
            if (f_do_push) begin
                f_waddr <= f_waddr + (ADDR_WIDTH+1)'(1);
                if (f_waddr == f_const_addr && wdata == f_const_data) begin
                    f_const_written <= 1'b1;
                end
            end
            if (f_do_pop) begin
                f_raddr <= f_raddr + (ADDR_WIDTH+1)'(1);
                if (f_raddr == f_const_addr) begin
                    f_const_written <= 1'b0;
                end
            end
        end

        // ---- Safety Assertions (INV-01 .. INV-06) ----
        if (f_past_valid) begin
            // INV-01: Synchronous reset clears occupancy and flags
            if (!$past(rst_n)) begin
                a_reset_count: assert (count == '0);
                a_reset_empty: assert (empty == 1'b1);
                a_reset_full:  assert (full  == 1'b0);
            end

            // INV-05: Flag and bound consistency
            a_count_bound:        assert (count <= COUNT_WIDTH'(DEPTH));
            a_empty_iff_zero:     assert (empty == (count == '0));
            a_full_iff_depth:     assert (full  == (count == COUNT_WIDTH'(DEPTH)));
            a_not_empty_and_full: assert (!(empty && full));

            // INV-02 / INV-03 / INV-04: Exact occupancy matches independent shadow counter
            a_count_matches_ref:  assert (count == f_count);

            // INV-04 explicit transition check: simultaneous push & pop holds count steady
            if ($past(rst_n) && $past(push) && $past(pop) && !$past(full) && !$past(empty)) begin
                a_simul_push_pop_stable: assert (count == $past(count));
            end

            // INV-06: Data integrity — symbolic tracked payload emerges intact at f_const_addr
            if (rst_n && f_const_written && (f_raddr == f_const_addr)) begin
                a_data_integrity: assert (!empty && rdata == f_const_data);
            end
        end

        // ---- Companion Cover Witnesses (Prevent Vacuous Passes) ----
        if (f_past_valid && rst_n) begin
            c_reach_full:           cover (full);
            c_reach_empty_again:    cover (empty && (f_waddr > 0));
            c_simul_push_pop_mid:   cover (push && pop && !full && !empty);
            c_push_while_full:      cover (push && full);
            c_pop_while_empty:      cover (pop && empty);
            c_pointer_wrap:         cover (f_waddr >= (ADDR_WIDTH+1)'(DEPTH + 2));
            c_tracked_data_popped:  cover (f_const_written && (f_raddr == f_const_addr) && pop);
        end
    end
`endif

endmodule
