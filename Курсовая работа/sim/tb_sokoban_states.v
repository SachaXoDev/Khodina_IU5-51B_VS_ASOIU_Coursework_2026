// ============================================================================
// File: tb_sokoban_states.v
// Module: tb_sokoban_states
// Description: Verifies Sokoban win/lose states and R-restart (RTL model).
//   Scenario 1: box pushed into corner 11/18/81/88 -> GAME_STATUS = 2 (lose).
//   Scenario 2: pressing R after lose -> fresh game (moves=0, status=0).
//   Scenario 3: winning route -> GAME_STATUS = 1 (win).
//   Scenario 4: pressing R after win -> fresh game (moves=0, status=0).
// ============================================================================
`timescale 1ns / 1ps

module tb_sokoban_states;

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
            repeat (20) @(posedge clk);
        end
    endtask

    task reset_dut;
        begin
            rst = 1'b1;
            ext_key_data = 16'h0000;
            ext_key_strobe = 1'b0;
            repeat (5) @(posedge clk);
            rst = 1'b0;
            @(negedge clk);
        end
    endtask

    task check_state(input integer case_no, input integer expected_moves,
                     input integer expected_status);
        integer status;
        begin
            #100;
            total = total + 1;
            status = dut.u_mmio.game_status;
            $display("STATE %0d: moves = %0d (expected %0d), status = %0d (expected %0d)",
                     case_no, ext_moves_count, expected_moves, status, expected_status);
            if (ext_moves_count === expected_moves && status === expected_status) begin
                passed = passed + 1;
                $display("  >>> STATE %0d PASSED", case_no);
            end else begin
                $display("  >>> STATE %0d FAILED", case_no);
            end
        end
    endtask

    initial begin
        clk = 0;
        rst = 1;
        ext_key_data = 16'h0000;
        ext_key_strobe = 1'b0;
        passed = 0;
        total = 0;

        $display("================================================================");
        $display("=== SOKOBAN ENDGAME STATES: WIN / LOSE / RESTART               ===");
        $display("================================================================");

        // Scenario 1: push box into top-left corner 11 -> lose
        reset_dut;
        wait_for_input_poll();
        send_key("s"); send_key("s"); send_key("s"); send_key("s");
        send_key("w"); send_key("d"); send_key("d"); send_key("d");
        send_key("s"); send_key("a"); send_key("a"); send_key("a");
        send_key("s"); send_key("a");
        send_key("w"); send_key("w"); send_key("w"); send_key("w");
        check_state(1, 18, 2);

        // Scenario 2: R after lose -> new game
        send_key("r");
        check_state(2, 0, 0);

        // Scenario 3: winning route -> win
        reset_dut;
        wait_for_input_poll();
        send_key("s"); send_key("s"); send_key("s"); send_key("s");
        send_key("d"); send_key("d"); send_key("d"); send_key("d");
        send_key("s"); send_key("d"); send_key("w"); send_key("w");
        check_state(3, 12, 1);

        // Scenario 4: R after win -> new game
        send_key("r");
        check_state(4, 0, 0);

        $display("----------------------------------------------------------------");
        $display("SOKOBAN STATES SUMMARY: %0d/%0d scenarios passed", passed, total);
        if (passed == total)
            $display(">>> TEST PASSED: win/lose/restart verified! <<<");
        else
            $display(">>> TEST FAILED: not all endgame scenarios passed <<<");
        $display("================================================================");
        $finish;
    end

endmodule
