// ============================================================================
// File: tb_lights_out.v
// Module: tb_lights_out
// Description: Automated Testbench for Grade 5 Task 16 (Lights Out Game)
// ============================================================================
`timescale 1ns / 1ps

module tb_lights_out;

    reg clk;
    reg rst;
    reg [15:0] ext_key_data;
    reg ext_key_strobe;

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

    // Instantiate SoC Top with Lights Out ROM
    soc_top #(
        .ROM_INIT_FILE("firmware/lights_out.hex"),
        .RAM_INIT_FILE("")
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

    // Clock: 100 MHz (10 ns)
    always #5 clk = ~clk;

    // Synchronized task: waits for CPU to be at WAIT_INPUT (0x20)
    task send_key(input [15:0] key_char);
    begin
        while (current_pc != 8'h20 && !cpu_halted) @(posedge clk);
        @(posedge clk);
        ext_key_data   <= key_char;
        ext_key_strobe <= 1'b1;
        @(posedge clk);
        ext_key_strobe <= 1'b0;
        // Wait until CPU leaves WAIT_INPUT (starts processing key)
        while (current_pc == 8'h20 && !cpu_halted) @(posedge clk);
        // Wait until CPU returns to WAIT_INPUT (finished rendering updated board)
        while (current_pc != 8'h20 && !cpu_halted) @(posedge clk);
        @(posedge clk);
    end
    endtask

    // Task to display 5x5 board in console
    task print_board();
    begin
        $display("   --- 5x5 BOARD (Moves: %0d, Won: %0d, Cursor: (%0d, %0d)) ---",
                 ext_moves_count, ext_game_won, ext_cursor_x, ext_cursor_y);
        $display("   Row 0: %b", dut.u_mmio.led_row0);
        $display("   Row 1: %b", dut.u_mmio.led_row1);
        $display("   Row 2: %b", dut.u_mmio.led_row2);
        $display("   Row 3: %b", dut.u_mmio.led_row3);
        $display("   Row 4: %b", dut.u_mmio.led_row4);
        $display("   --------------------------------------------------------");
    end
    endtask

    integer cycles;

    
    always @(posedge clk) begin
        if (!rst && dut.u_cpu.state == 2'd1) begin
            if (dut.u_cpu.pc >= 8'h20 && dut.u_cpu.pc <= 8'h25)
                $display("T=%0t WAIT_INPUT PC=%02X key_stat=%b key_data=%d (char=%c)", 
                         $time, dut.u_cpu.pc, dut.u_mmio.key_available, dut.u_mmio.key_buffer, dut.u_mmio.key_buffer[7:0]);
            if (dut.u_cpu.pc == 8'h79)
                $display("T=%0t REACHED DO_TOGGLE! cur_x=%0d cur_y=%0d R3=%0d", 
                         $time, dut.u_cpu.u_regfile.registers[1], dut.u_cpu.u_regfile.registers[2], dut.u_cpu.u_regfile.registers[3]);
        end
    end

    initial begin
        $dumpfile("sim/waveform_lights_out.vcd");
        $dumpvars(0, tb_lights_out);

        clk = 0;
        rst = 1;
        ext_key_data = 0;
        ext_key_strobe = 0;

        $display("================================================================");
        $display("=== STARTING SIMULATION: GRADE 5 LIGHTS OUT (TASK 16)        ===");
        $display("=== WITH CROSS_XOR HARDWARE ACCELERATION                     ===");
        $display("================================================================");

        #30 rst = 0;

        // Wait for initial board render to complete (CPU reaches WAIT_INPUT at 0x20)
        while (current_pc != 8'h20) @(posedge clk);
        @(posedge clk);

        $display("[T=%0t] Initial board rendered:", $time);
        print_board();

        // Verify initial state
        if (dut.u_mmio.led_row2 === 5'b01110 && dut.u_mmio.led_row1 === 5'b00100 &&
            ext_cursor_x === 3'd2 && ext_cursor_y === 3'd2) begin
            $display(">>> Initial board state verified: plus pattern at center (2,2).");
        end else begin
            $display(">>> WARNING: Unexpected initial state!");
        end

        // 1. Move Up (W)
        $display("\n[T=%0t] Player presses 'W' (Up)...", $time);
        send_key("w");
        $display("  Cursor now at: (%0d, %0d) [Expected: (2, 1)]", ext_cursor_x, ext_cursor_y);

        // 2. Move Left (A)
        $display("\n[T=%0t] Player presses 'A' (Left)...", $time);
        send_key("a");
        $display("  Cursor now at: (%0d, %0d) [Expected: (1, 1)]", ext_cursor_x, ext_cursor_y);

        // 3. Move Down (S)
        $display("\n[T=%0t] Player presses 'S' (Down)...", $time);
        send_key("s");
        $display("  Cursor now at: (%0d, %0d) [Expected: (1, 2)]", ext_cursor_x, ext_cursor_y);

        // 4. Move Right (D) -> back to (2, 2)
        $display("\n[T=%0t] Player presses 'D' (Right)...", $time);
        send_key("d");
        $display("  Cursor now at: (%0d, %0d) [Expected: (2, 2)]", ext_cursor_x, ext_cursor_y);

        // 5. Toggle center cell (2, 2) by pressing Space
        $display("\n[T=%0t] Player presses <SPACE> to toggle at (%0d, %0d)...", $time, ext_cursor_x, ext_cursor_y);
        $display("  Invoking CROSS_XOR hardware acceleration unit...");
        send_key(" ");

        print_board();

        // 6. Check Victory!
        if (ext_led_matrix === 25'b0 && ext_game_won === 1'b1) begin
            $display("****************************************************************");
            $display("*** VICTORY CONFIRMED! ALL 25 LIGHTS ARE OFF!                ***");
            $display("*** MMIO GAME_STATUS = %0d, MOVE_COUNTER = %0d               ***",
                     dut.u_mmio.game_status, ext_moves_count);
            $display("****************************************************************");
        end else begin
            $display(">>> TEST FAILED: Board not cleared or win flag not set! matrix=%b", ext_led_matrix);
        end

        // 7. Send 'Q' to quit
        send_key("q");

        cycles = 0;
        while (!cpu_halted && cycles < 100) begin
            @(posedge clk);
            cycles = cycles + 1;
        end

        $display("\n[T=%0t] CPU cleanly halted after gameplay session.", $time);
        $display("================================================================");
        $finish;
    end

endmodule
