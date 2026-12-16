// ============================================================================
// File: soc_cocotb_top.v
// Description: Flat wrapper for the cocotb graphical bridge.
// ============================================================================
`timescale 1ns / 1ps

module soc_cocotb_top(
    input  wire        clk,
    input  wire        rst,
    input  wire [15:0] ext_key_data,
    input  wire        ext_key_strobe,

    output wire [24:0] ext_led_matrix,
    output wire [2:0]  ext_cursor_x,
    output wire [2:0]  ext_cursor_y,
    output wire [15:0] ext_moves_count,
    output wire        ext_game_won,
    output wire [15:0] ext_rpn_display,
    output wire        cpu_halted,
    output wire        sim_halt_requested,
    output wire [7:0]  current_pc,
    output wire [15:0] r15_flags
);

    soc_top #(
        .ROM_INIT_FILE("firmware/sokoban.hex")
    ) dut (
        .clk(clk),
        .rst(rst),
        .ext_key_data(ext_key_data),
        .ext_key_strobe(ext_key_strobe),
        .ext_led_matrix(ext_led_matrix),
        .ext_cursor_x(ext_cursor_x),
        .ext_cursor_y(ext_cursor_y),
        .ext_moves_count(ext_moves_count),
        .ext_game_won(ext_game_won),
        .ext_rpn_display(ext_rpn_display),
        .cpu_halted(cpu_halted),
        .sim_halt_requested(sim_halt_requested),
        .current_pc(current_pc),
        .r15_flags(r15_flags)
    );

endmodule
