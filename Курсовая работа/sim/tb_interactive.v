// ============================================================================
// File: tb_interactive.v
// Module: tb_interactive
// Description: Interactive Testbench Bridge for the 16-bit SoC.
//
//   Runs the REAL Verilog model and links it to the terminal:
//   * when the firmware polls MMIO[0xFF02] (keyboard status) and no key is
//     pending, the simulator blocks in $fgetc() until the player presses a
//     key, then pulses ext_key_strobe for exactly one clock;
//   * every character the firmware writes to MMIO[0xFF00] (UART_TX) is
//     flushed to stdout immediately;
//   * before each blocking read a status marker is printed, so the terminal
//     front-end (sim/play_rtl.py) can redraw the frame:
//         @MOVES <n>
//         @STATUS <0|1|2>   (0=playing, 1=win, 2=lose)
//
//   No Python emulator is involved: the CPU, the PUSH_LOGIC accelerator and
//   the MMIO peripherals are the synthesizable RTL modules.
//
//   Usage:  vvp sim/tb_interactive.vvp            (stdin must be a terminal
//                                                   or a pipe)
//           vvp sim/tb_interactive.vvp +dump      (also writes VCD)
// ============================================================================
`timescale 1ns / 1ps

module tb_interactive;

    reg clk;
    reg rst;
    reg [15:0] ext_key_data;
    reg        ext_key_strobe;

    wire [24:0] ext_led_matrix;
    wire [2:0]  ext_cursor_x;
    wire [2:0]  ext_cursor_y;
    wire [15:0] ext_moves_count;
    wire        ext_game_won;
    wire [15:0] ext_rpn_display;
    wire        cpu_halted;
    wire        sim_halt_requested;
    wire [7:0]  current_pc;
    wire [15:0] r15_flags;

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

    // 100 MHz simulation clock
    always #5 clk = ~clk;

    integer kbd_fd;
    integer c;
    reg     key_pending;

    initial begin
        if ($test$plusargs("dump")) begin
            $dumpfile("sim/waveform_sokoban_interactive.vcd");
            $dumpvars(0, tb_interactive);
        end

        clk            = 1'b0;
        rst            = 1'b1;
        ext_key_data   = 16'h0000;
        ext_key_strobe = 1'b0;
        key_pending    = 1'b0;

        // stdin is a terminal (or a pipe from the launcher): byte-oriented read
        kbd_fd = $fopen("/dev/stdin", "r");
        if (kbd_fd == 0) begin
            $display("ERROR: cannot open /dev/stdin; run via 'make play'.");
            $finish;
        end

        #40;
        @(negedge clk);
        rst = 1'b0;

        wait (cpu_halted);
        $display("\n[SIM] CPU halted, simulation finished.");
        $fflush();
        $finish;
    end

    // Flush UART characters as soon as they are written, otherwise the map
    // stays in the stdio buffer while the simulator waits for a key.
    always @(posedge clk) begin
        if (!rst && dut.u_mmio.bus_we && dut.u_mmio.bus_addr == 16'hFF00)
            $fflush();
    end

    // Keyboard bridge: block on the real terminal exactly when the firmware
    // polls an empty keyboard status register.
    always @(posedge clk) begin
        if (!rst && !cpu_halted && !key_pending && !ext_key_strobe &&
            dut.u_mmio.bus_re && dut.u_mmio.bus_addr == 16'hFF02 &&
            !dut.u_mmio.key_available) begin

            $write("@MOVES %0d\n@STATUS %0d\n",
                   dut.u_mmio.move_counter, dut.u_mmio.game_status);
            $fflush();

            c = $fgetc(kbd_fd);
            if (c < 0) begin
                $display("\n[SIM] End of keyboard input.");
                $finish;
            end

            ext_key_data   <= c & 16'h00FF;
            ext_key_strobe <= 1'b1;
            key_pending    <= 1'b1;
        end else begin
            ext_key_strobe <= 1'b0;
            // The key is consumed when the firmware reads MMIO[0xFF01]
            if (key_pending && dut.u_mmio.bus_re &&
                dut.u_mmio.bus_addr == 16'hFF01 &&
                dut.u_mmio.key_available)
                key_pending <= 1'b0;
        end
    end

endmodule
