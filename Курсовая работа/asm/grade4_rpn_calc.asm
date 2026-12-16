// ============================================================================
// 16-bit CPU Assembly: Grade 4 Task 16 (RPN Calculator)
// Description: Reverse Polish Notation Calculator with Stack in RAM and MMIO.
// MMIO Ports:
//   0xFF00 : UART Output (ASCII char)
//   0xFF01 : Keyboard Input (ASCII char / code)
//   0xFF02 : Keyboard Status (1 = key ready, 0 = waiting)
//   0xFF20 : RPN Display Output (16-bit numeric display)
//   0xFFFF : Halt simulation
// Registers:
//   R13 (SP) : Stack Pointer (starts at RAM 0x70)
//   R1       : Current accumulated number
//   R2       : Incoming key code
//   R3       : Base MMIO address (0xFF00)
//   R11      : Display MMIO address (0xFF20)
//   R4       : Operand A / temporary
//   R5       : Operand B
//   R6       : Result of operation
//   R8       : Constant 1
// ============================================================================

INIT:
    // Initialize Stack Pointer to RAM address 0x70 (112)
    LDI  R13, 112
    LDI  R1, 0              // CURRENT_NUM = 0
    LDI  R8, 1              // Constant 1

    // Load MMIO Base (0xFF00) into R3, and Display Port (0xFF20) into R11
    LDI  R3, 0
    LDH  R3, 255            // R3 = 0xFF00
    LDI  R11, 32            // 0x20 = 32
    LDH  R11, 255           // R11 = 0xFF20

WAIT_KEY:
    // Poll Keyboard Status at MMIO[0xFF02]
    LOAD R2, [R3 + 2]       // Read KEY_STAT (0xFF02)
    CMP  R2, R0
    BEQ  WAIT_KEY           // If 0, keep waiting

    // Read Key Data from MMIO[0xFF01]
    LOAD R2, [R3 + 1]       // Read KEY_DATA (0xFF01)

    // Check for 'Q' or 'q' (Quit / Halt)
    LDI  R4, 81             // 'Q'
    CMP  R2, R4
    BEQ  DO_QUIT
    LDI  R4, 113            // 'q'
    CMP  R2, R4
    BEQ  DO_QUIT

    // Check for ' ' (Space = 32) or Enter (10 / 13) -> Push current number
    LDI  R4, 32             // Space
    CMP  R2, R4
    BEQ  DO_PUSH_NUM
    LDI  R4, 10             // Line Feed
    CMP  R2, R4
    BEQ  DO_PUSH_NUM
    LDI  R4, 13             // Carriage Return
    CMP  R2, R4
    BEQ  DO_PUSH_NUM

    // Check for '+' (ASCII 43)
    LDI  R4, 43
    CMP  R2, R4
    BEQ  DO_ADD

    // Check for '-' (ASCII 45)
    LDI  R4, 45
    CMP  R2, R4
    BEQ  DO_SUB

    // Check if key is a digit '0' (48) .. '9' (57)
    LDI  R4, 48             // '0'
    CMP  R2, R4
    BLT  WAIT_KEY           // If < '0', ignore
    LDI  R5, 57             // '9'
    CMP  R5, R2
    BLT  WAIT_KEY           // If > '9', ignore

    // Digit entered: CURRENT_NUM = CURRENT_NUM * 10 + (key - 48)
    // R1 * 10 = (R1 << 3) + (R1 << 1)
    SHL  R6, R1, 3          // R6 = R1 * 8
    SHL  R7, R1, 1          // R7 = R1 * 2
    ADD  R1, R6, R7         // R1 = R1 * 10
    SUB  R2, R2, R4         // R2 = digit value (0..9)
    ADD  R1, R1, R2         // R1 = CURRENT_NUM * 10 + digit
    JMP  WAIT_KEY

DO_PUSH_NUM:
    // Push R1 onto RAM stack: RAM[--SP] = R1
    SUB  R13, R13, R8       // SP = SP - 1
    STORE R1, [R13 + 0]     // RAM[SP] = R1

    // Update MMIO Display (0xFF20)
    STORE R1, [R11 + 0]     // 0xFF20 = R1

    LDI  R1, 0              // Reset CURRENT_NUM = 0
    JMP  WAIT_KEY

DO_ADD:
    // Pop operand B: R5 = RAM[SP++]
    LOAD R5, [R13 + 0]
    ADD  R13, R13, R8

    // Pop operand A: R4 = RAM[SP++]
    LOAD R4, [R13 + 0]
    ADD  R13, R13, R8

    // Compute result: R6 = A + B
    ADD  R6, R4, R5

    // Push result back: RAM[--SP] = R6
    SUB  R13, R13, R8
    STORE R6, [R13 + 0]

    // Update MMIO Display (0xFF20)
    STORE R6, [R11 + 0]
    JMP  WAIT_KEY

DO_SUB:
    // Pop operand B: R5 = RAM[SP++]
    LOAD R5, [R13 + 0]
    ADD  R13, R13, R8

    // Pop operand A: R4 = RAM[SP++]
    LOAD R4, [R13 + 0]
    ADD  R13, R13, R8

    // Compute result: R6 = A - B
    SUB  R6, R4, R5

    // Push result back: RAM[--SP] = R6
    SUB  R13, R13, R8
    STORE R6, [R13 + 0]

    // Update MMIO Display (0xFF20)
    STORE R6, [R11 + 0]
    JMP  WAIT_KEY

DO_QUIT:
    HALT
