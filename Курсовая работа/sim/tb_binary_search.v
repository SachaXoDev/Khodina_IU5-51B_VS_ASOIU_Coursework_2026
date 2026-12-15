// ============================================================================
// File: tb_binary_search.v
// Module: tb_binary_search
// Description: Automated Testbench for Grade 3 Task 16 (Binary Search).
//              Runs THREE test vectors on the same RTL model:
//                1) target 77  -> index 6
//                2) target 10  -> index 0
//                3) target 50  -> 0xFFFF (not found)
//              RAM is reloaded between cases through the hierarchical array.
// ============================================================================
`timescale 1ns / 1ps

module tb_binary_search;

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

    soc_top #(
        .ROM_INIT_FILE("firmware/binary_search.hex"),
        .RAM_INIT_FILE("firmware/binary_search_data.hex")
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

    // Human-readable trace of the actual RTL binary-search iterations.
    always @(posedge clk) begin
        if (!rst && dut.u_cpu.state == 2'd1) begin
            case (dut.u_cpu.pc)
                8'h0B: $display("    step: LOW=%0d HIGH=%0d MID=%0d A[MID]=%0d TARGET=%0d",
                                dut.u_cpu.u_regfile.registers[2],
                                dut.u_cpu.u_regfile.registers[3],
                                dut.u_cpu.u_regfile.registers[4],
                                dut.u_cpu.u_regfile.registers[7],
                                dut.u_cpu.u_regfile.registers[1]);
                8'h12: $display("    -> FOUND: write index %0d to RAM[0x01]",
                                dut.u_cpu.u_regfile.registers[4]);
                8'h14: $display("    -> NOT FOUND: write 0xFFFF to RAM[0x01]");
            endcase
        end
    end

    // Sorted array used by all cases: RAM[0x10..0x1F]
    task load_case(input [15:0] target);
        integer i;
        begin
            for (i = 0; i < 256; i = i + 1)
                dut.u_memory.ram[i] = 16'h0000;

            dut.u_memory.ram[0]  = target;
            dut.u_memory.ram[2]  = 16'd16;
            dut.u_memory.ram[16] = 16'd10;
            dut.u_memory.ram[17] = 16'd20;
            dut.u_memory.ram[18] = 16'd35;
            dut.u_memory.ram[19] = 16'd42;
            dut.u_memory.ram[20] = 16'd55;
            dut.u_memory.ram[21] = 16'd68;
            dut.u_memory.ram[22] = 16'd77;
            dut.u_memory.ram[23] = 16'd89;
            dut.u_memory.ram[24] = 16'd99;
            dut.u_memory.ram[25] = 16'd120;
            dut.u_memory.ram[26] = 16'd150;
            dut.u_memory.ram[27] = 16'd200;
            dut.u_memory.ram[28] = 16'd310;
            dut.u_memory.ram[29] = 16'd450;
            dut.u_memory.ram[30] = 16'd500;
            dut.u_memory.ram[31] = 16'd999;
        end
    endtask

    task run_case(input [15:0] target, input [15:0] expected,
                  input integer case_no);
        integer cycles;
        begin
            load_case(target);

            $display("CASE %0d: search %0d in [10,20,35,42,55,68,77,89,99,120,150,200,310,450,500,999]",
                     case_no, target);

            rst = 1'b1;
            repeat (5) @(posedge clk);
            rst = 1'b0;
            @(negedge clk);

            cycles = 0;
            while (!cpu_halted && cycles < 2000) begin
                @(posedge clk);
                cycles = cycles + 1;
            end
            #20;

            $display("  RESULT: expected = 0x%04X, got = 0x%04X, cycles = %0d",
                     expected, dut.u_memory.ram[1], cycles);
            total = total + 1;
            if (dut.u_memory.ram[1] === expected && cpu_halted) begin
                passed = passed + 1;
                $display("  >>> CASE %0d PASSED", case_no);
            end else begin
                $display("  >>> CASE %0d FAILED", case_no);
            end
        end
    endtask

    initial begin
        $dumpfile("sim/waveform_binary_search.vcd");
        $dumpvars(0, tb_binary_search);

        clk = 0;
        rst = 1;
        ext_key_data = 0;
        ext_key_strobe = 0;
        passed = 0;
        total = 0;

        $display("================================================================");
        $display("=== GRADE 3 BINARY SEARCH (TASK 16): 3 TEST VECTORS           ===");
        $display("================================================================");
        #20;

        run_case(16'd77, 16'd6,    1);
        run_case(16'd10, 16'd0,    2);
        run_case(16'd50, 16'hFFFF, 3);

        $display("----------------------------------------------------------------");
        $display("BINARY SEARCH SUMMARY: %0d/%0d cases passed", passed, total);
        if (passed == total)
            $display(">>> TEST PASSED: all binary-search vectors verified! <<<");
        else
            $display(">>> TEST FAILED: not all vectors passed <<<");
        $display("================================================================");
        $finish;
    end

endmodule
