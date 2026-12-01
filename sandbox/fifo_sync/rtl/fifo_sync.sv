// Synchronous First-Word Fall-Through (FWFT) FIFO — IP-safe dv-harness sandbox DUT.
// Define `BUG_INJECT` to enable a realistic simultaneous push+pop occupancy bug
// for practicing waveform debug, cocotb root-causing, and SymbiYosys CEX analysis.

`timescale 1ns/1ps

module fifo_sync #(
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

    localparam int ADDR_WIDTH = $clog2(DEPTH);

    logic [DATA_WIDTH-1:0]  mem [0:DEPTH-1];
    logic [ADDR_WIDTH-1:0]  wptr;
    logic [ADDR_WIDTH-1:0]  rptr;

    logic do_push;
    logic do_pop;

    assign full    = (count == COUNT_WIDTH'(DEPTH));
    assign empty   = (count == COUNT_WIDTH'(0));
    assign do_push = push && !full;
    assign do_pop  = pop  && !empty;
    assign rdata   = empty ? {DATA_WIDTH{1'b0}} : mem[rptr];

    always_ff @(posedge clk) begin
        if (!rst_n) begin
            wptr  <= '0;
            rptr  <= '0;
            count <= '0;
        end else begin
            if (do_push) begin
                mem[wptr] <= wdata;
                wptr      <= wptr + ADDR_WIDTH'(1);
            end

            if (do_pop) begin
                rptr <= rptr + ADDR_WIDTH'(1);
            end

`ifdef BUG_INJECT
            // Intentional realistic bug: `if / else if` forgets the simultaneous
            // `do_push && do_pop` case, erroneously incrementing `count` instead
            // of holding occupancy constant!
            if (do_push) begin
                count <= count + COUNT_WIDTH'(1);
            end else if (do_pop) begin
                count <= count - COUNT_WIDTH'(1);
            end
`else
            unique case ({do_push, do_pop})
                2'b10:   count <= count + COUNT_WIDTH'(1);
                2'b01:   count <= count - COUNT_WIDTH'(1);
                default: count <= count;
            endcase
`endif
        end
    end

endmodule
