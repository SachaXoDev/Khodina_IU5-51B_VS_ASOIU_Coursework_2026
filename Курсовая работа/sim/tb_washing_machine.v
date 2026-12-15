// ============================================================================
// File: tb_washing_machine.v
// Module: tb_washing_machine
// Description: Automated Testbench for Grade 4 Task 23 (Washing Machine).
//              Runs THREE scenarios:
//                1) full cycle from reset;
//                2) reset in the middle of stage 3, then full restart;
//                3) reset in the middle of stage 1, then full restart.
// ============================================================================
`timescale 1ns / 1ps

module tb_washing_machine;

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
        .ROM_INIT_FILE("firmware/washing_machine.hex")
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

    wire [4:0] stage_leds = ext_led_matrix[4:0];

    reg s1, s2, s3, s4, s5;
    reg injected;
    reg [15:0] last_timer;
    integer passed;
    integer total;

    task run_cycle(input integer reset_stage, input integer case_no);
        integer cycles;
        begin
            rst = 1'b1;
            repeat (5) @(posedge clk);
            rst = 1'b0;
            @(negedge clk);

            s1 = 0; s2 = 0; s3 = 0; s4 = 0; s5 = 0;
            injected = 0;
            last_timer = 16'hFFFF;
            cycles = 0;

            if (reset_stage == 0)
                $display("CASE %0d: full cycle from reset", case_no);
            else
                $display("CASE %0d: reset after stage %0d, then full restart",
                         case_no, reset_stage);

            while (!cpu_halted && cycles < 300000) begin
                @(posedge clk);

                if (ext_rpn_display != last_timer) begin
                    last_timer = ext_rpn_display;
                    if (ext_rpn_display != 0)
                        $display("      timer -> %0d", ext_rpn_display);
                end

                if (stage_leds == 5'b00001 && !s1) begin
                    s1 = 1;
                    $display("    stage 1: WATER FILL, LED=0x01, timer=%0d", ext_rpn_display);
                end
                if (stage_leds == 5'b00010 && !s2) begin
                    s2 = 1;
                    $display("    stage 2: WASH, LED=0x02, timer=%0d", ext_rpn_display);
                end
                if (stage_leds == 5'b00100 && !s3) begin
                    s3 = 1;
                    $display("    stage 3: DRAIN, LED=0x04, timer=%0d", ext_rpn_display);
                end
                if (stage_leds == 5'b01000 && !s4) begin
                    s4 = 1;
                    $display("    stage 4: SPIN, LED=0x08, timer=%0d", ext_rpn_display);
                end
                if (stage_leds == 5'b10000 && !s5) begin
                    s5 = 1;
                    $display("    stage 5: DONE, LED=0x10, timer=%0d", ext_rpn_display);
                end

                // Inject a mid-cycle reset after the selected stage was seen
                if (reset_stage != 0 && !injected &&
                    ((reset_stage == 1 && s1) ||
                     (reset_stage == 2 && s2) ||
                     (reset_stage == 3 && s3) ||
                     (reset_stage == 4 && s4))) begin
                    injected = 1;
                    $display("  [reset injected after stage %0d]", reset_stage);
                    rst = 1'b1;
                    repeat (5) @(posedge clk);
                    rst = 1'b0;
                    s1 = 0; s2 = 0; s3 = 0; s4 = 0; s5 = 0;
                    cycles = 0;
                end

                cycles = cycles + 1;
            end
            #50;

            $display("  RESULT: Fill=%0d Wash=%0d Drain=%0d Spin=%0d Done=%0d Halt=%0d",
                     s1, s2, s3, s4, s5, cpu_halted);

            total = total + 1;
            if (s1 && s2 && s3 && s4 && s5 && cpu_halted) begin
                passed = passed + 1;
                $display("  >>> CASE %0d PASSED", case_no);
            end else begin
                $display("  >>> CASE %0d FAILED", case_no);
            end
        end
    endtask

    initial begin
        $dumpfile("sim/waveform_washing_machine.vcd");
        $dumpvars(0, tb_washing_machine);

        $display("================================================================");
        $display("=== GRADE 4 WASHING MACHINE (TASK 23): 3 TEST SCENARIOS       ===");
        $display("================================================================");

        clk = 0;
        rst = 1;
        ext_key_data = 16'h0000;
        ext_key_strobe = 1'b0;
        passed = 0;
        total = 0;

        #30;

        run_cycle(0, 1);   // full cycle
        run_cycle(3, 2);   // reset during drain, then restart
        run_cycle(1, 3);   // reset during fill, then restart

        $display("----------------------------------------------------------------");
        $display("WASHING MACHINE SUMMARY: %0d/%0d scenarios passed", passed, total);
        if (passed == total)
            $display(">>> TEST PASSED: all washing-machine scenarios verified! <<<");
        else
            $display(">>> TEST FAILED: not all scenarios passed <<<");
        $display("================================================================");
        $finish;
    end

endmodule
