// ============================================================================
// File: tb_sokoban.v
// Module: tb_sokoban
// Description: Automated Testbench for Grade 5 Task 18 (Sokoban + PUSH_LOGIC).
//              Runs THREE scenarios:
//                1) winning route (12 moves) -> GAME_STATUS = 1;
//                2) blocked moves into a wall -> counter stays 0, no win;
//                3) partial route (4 moves down) -> counter = 4, no win.
// ============================================================================
`timescale 1ns / 1ps

module tb_sokoban;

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

    always #5 clk = ~clk;

    integer passed;
    integer total;
    integer out_of_field;

    // Safety monitor: the player position must always stay inside 0..99.
    always @(posedge clk) begin
        if (!rst && !cpu_halted && dut.u_memory.ram[0] > 16'd99) begin
            out_of_field = 1;
            $display("  !!! PLAYER OUT OF FIELD: pos=%0d", dut.u_memory.ram[0]);
        end
    end

    task wait_for_input_poll;
        begin
            while (!(dut.u_mmio.bus_re && dut.u_mmio.bus_addr == 16'hFF02) && !cpu_halted)
                @(posedge clk);
            repeat (5) @(posedge clk);
        end
    endtask

    task send_key(input [15:0] k);
        begin
            wait_for_input_poll();

            @(posedge clk);
            ext_key_data   <= k;
            ext_key_strobe <= 1'b1;
            @(posedge clk);
            ext_key_strobe <= 1'b0;
            @(posedge clk);

            while (dut.u_mmio.key_available && !cpu_halted) @(posedge clk);

            wait_for_input_poll();
            if (k == "q")
                $display("    key 'q': quit, CPU halted");
            else
                $display("    key '%c': player pos=%0d, moves=%0d, won=%0d",
                         k[7:0], dut.u_memory.ram[0], ext_moves_count, ext_game_won);
            repeat (20) @(posedge clk);
        end
    endtask

    task reset_dut;
        begin
            rst = 1'b1;
            ext_key_data = 16'h0000;
            ext_key_strobe = 1'b0;
            out_of_field = 0;
            repeat (5) @(posedge clk);
            rst = 1'b0;
            @(negedge clk);
        end
    endtask

    task check_case(input integer case_no, input integer expected_moves,
                    input integer expected_won);
        begin
            #100;
            total = total + 1;
            $display("CASE %0d: moves = %0d (expected %0d), won = %0d (expected %0d), out_of_field = %0d",
                     case_no, ext_moves_count, expected_moves, ext_game_won, expected_won, out_of_field);
            if (ext_moves_count === expected_moves && ext_game_won === expected_won && !out_of_field) begin
                passed = passed + 1;
                $display("  >>> CASE %0d PASSED", case_no);
            end else begin
                $display("  >>> CASE %0d FAILED", case_no);
            end
        end
    endtask

    task quit_game;
        begin
            send_key("q");
            while (!cpu_halted) @(posedge clk);
        end
    endtask

    initial begin
        $dumpfile("sim/waveform_sokoban.vcd");
        $dumpvars(0, tb_sokoban);

        clk = 0;
        rst = 1;
        ext_key_data = 16'h0000;
        ext_key_strobe = 1'b0;
        passed = 0;
        total = 0;
        out_of_field = 0;

        $display("================================================================");
        $display("=== GRADE 5 SOKOBAN (TASK 18): 3 TEST SCENARIOS               ===");
        $display("================================================================");

        // ------------------------------------------------------------------
        // Case 1: winning route
        // ------------------------------------------------------------------
        $display("CASE 1: winning route, 12 moves (s s s s d d d d s d w w)");
        reset_dut;
        wait_for_input_poll();

        send_key("s"); send_key("s"); send_key("s"); send_key("s");
        send_key("d"); send_key("d"); send_key("d"); send_key("d");
        send_key("s");
        send_key("d");
        send_key("w"); send_key("w");

        check_case(1, 12, 1);
        quit_game;

        // ------------------------------------------------------------------
        // Case 2: blocked moves into the upper wall
        // ------------------------------------------------------------------
        $display("CASE 2: three attempts to walk up into the wall");
        reset_dut;
        wait_for_input_poll();

        send_key("w"); send_key("w"); send_key("w");

        check_case(2, 0, 0);
        quit_game;

        // ------------------------------------------------------------------
        // Case 3: partial route, no victory
        // ------------------------------------------------------------------
        $display("CASE 3: four steps down, then stop");
        reset_dut;
        wait_for_input_poll();

        send_key("s"); send_key("s"); send_key("s"); send_key("s");

        check_case(3, 4, 0);
        quit_game;

        $display("----------------------------------------------------------------");
        $display("SOKOBAN SUMMARY: %0d/%0d scenarios passed", passed, total);
        if (passed == total)
            $display(">>> TEST PASSED: all Sokoban scenarios verified! <<<");
        else
            $display(">>> TEST FAILED: not all scenarios passed <<<");
        $display("================================================================");
        $finish;
    end

endmodule
