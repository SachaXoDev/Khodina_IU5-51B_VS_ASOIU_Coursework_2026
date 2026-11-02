// ============================================================================
// File: tb_rpn_calc.v
// Module: tb_rpn_calc
// Description: Automated Testbench for Grade 4 Task 16 (RPN Calculator)
// ============================================================================
`timescale 1ns / 1ps

module tb_rpn_calc;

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

    // Instantiate SoC Top with RPN Calculator ROM
    soc_top #(
        .ROM_INIT_FILE("firmware/rpn_calc.hex"),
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

    // Task to send key with strobe
    task send_key(input [15:0] key_char);
    begin
        @(posedge clk);
        ext_key_data   <= key_char;
        ext_key_strobe <= 1'b1;
        @(posedge clk);
        ext_key_strobe <= 1'b0;
        // Wait enough cycles for CPU to read key
        repeat(20) @(posedge clk);
    end
    endtask

    integer cycles;

    
    always @(posedge clk) begin
        if (!rst) begin
            if (dut.u_cpu.state == 2'd1) begin
                $display("T=%0t PC=%02X IR=%04X R1=%0d R2=%0d R13=%02X mem_we=%b mem_addr=%04X wdata=%0d", 
                         $time, dut.u_cpu.pc, dut.u_cpu.ir, dut.u_cpu.u_regfile.registers[1], dut.u_cpu.u_regfile.registers[2],
                         dut.u_cpu.u_regfile.registers[13], dut.cpu_mem_we, dut.cpu_mem_addr, dut.cpu_mem_wdata);
            end
        end
    end

    initial begin
        $dumpfile("sim/waveform_rpn_calc.vcd");
        $dumpvars(0, tb_rpn_calc);

        clk = 0;
        rst = 1;
        ext_key_data = 0;
        ext_key_strobe = 0;

        $display("================================================================");
        $display("=== STARTING SIMULATION: GRADE 4 RPN CALCULATOR (TASK 16)    ===");
        $display("================================================================");

        #30 rst = 0;
        #50;

        $display("[T=%0t] Calculating RPN: '45 15 + 8 -' ...", $time);

        // Enter 45 <Space>
        send_key("4");
        send_key("5");
        send_key(" ");
        $display("[T=%0t] Pushed 45 -> Display: %0d", $time, ext_rpn_display);

        // Enter 15 <Space>
        send_key("1");
        send_key("5");
        send_key(" ");
        $display("[T=%0t] Pushed 15 -> Display: %0d", $time, ext_rpn_display);

        // Operation '+'
        send_key("+");
        $display("[T=%0t] Executed '+' -> Display: %0d (Expected: 60)", $time, ext_rpn_display);

        // Enter 8 <Space>
        send_key("8");
        send_key(" ");
        $display("[T=%0t] Pushed 8 -> Display: %0d", $time, ext_rpn_display);

        // Operation '-'
        send_key("-");
        $display("[T=%0t] Executed '-' -> Display: %0d (Expected: 52)", $time, ext_rpn_display);

        // Send 'Q' to quit
        send_key("Q");

        cycles = 0;
        while (!cpu_halted && cycles < 100) begin
            @(posedge clk);
            cycles = cycles + 1;
        end

        #20;
        $display("----------------------------------------------------------------");
        $display("Final Verification Result:");
        $display("  RPN Display Output [0xFF20]: %0d (0x%04X)", ext_rpn_display, ext_rpn_display);
        $display("  Expected Result            : 52");

        if (ext_rpn_display === 16'd52) begin
            $display(">>> TEST PASSED: RPN Calculator evaluated expression correctly (52)!");
        end else begin
            $display(">>> TEST FAILED: Expected 52, got %0d", ext_rpn_display);
        end
        $display("================================================================");

        $finish;
    end

endmodule
