// ============================================================================
// 16-bit CPU Assembly: Grade 5 Task 16 (Lights Out 5x5 Game)
// Description: Interactive Lights Out Puzzle with CROSS_XOR Hardware Acceleration.
// MMIO Registers:
//   0xFF00 : UART Output
//   0xFF01 : Keyboard Input (ASCII / Navigation: 1=Up, 2=Down, 3=Left, 4=Right, 5=Click, 6=Reset, 7=Quit)
//   0xFF02 : Keyboard Status (1 = key available, 0 = wait)
//   0xFF10 : LED Row 0 (bits [4:0])
//   0xFF11 : LED Row 1 (bits [4:0])
//   0xFF12 : LED Row 2 (bits [4:0])
//   0xFF13 : LED Row 3 (bits [4:0])
//   0xFF14 : LED Row 4 (bits [4:0])
//   0xFF15 : Cursor coordinates: [2:0]=cur_x, [5:3]=cur_y
//   0xFF16 : Move counter
//   0xFF17 : Game status (0 = playing, 1 = victory!)
// Registers:
//   R1  : cur_x (0..4)
//   R2  : cur_y (0..4)
//   R3  : move_counter
//   R4  : row 0 state (bits [4:0])
//   R5  : row 1 state
//   R6  : row 2 state
//   R7  : row 3 state
//   R8  : row 4 state
//   R9  : constant 64 (row increment for CROSS_XOR control word)
//   R11 : MMIO LED base pointer (0xFF10)
//   R12 : MMIO Control pointer (0xFF00)
//   R13 : Scratch / Key data
//   R14 : Scratch / Bounds
//   R15 : Constant 1
// ============================================================================

START:
    // Setup MMIO pointers: R12 = 0xFF00, R11 = 0xFF10
    LDI  R12, 0
    LDH  R12, 255           // R12 = 0xFF00 (Keyboard / UART)
    LDI  R11, 16
    LDH  R11, 255           // R11 = 0xFF10 (LED Matrix / Cursor / Moves)

    LDI  R15, 1             // Constant 1
    LDI  R9, 64             // Constant 64 (1 << 6 for row index step)

RESET_GAME:
    // Initialize cursor to center (2, 2)
    LDI  R1, 2              // cur_x = 2
    LDI  R2, 2              // cur_y = 2
    LDI  R3, 0              // move_counter = 0

    // Initial solvable board: Plus pattern centered at (2, 2)
    // Toggled by clicking (2, 2)
    // Row 0: 00000 (0)
    // Row 1: 00100 (4)
    // Row 2: 01110 (14)
    // Row 3: 00100 (4)
    // Row 4: 00000 (0)
    LDI  R4, 0              // Row 0
    LDI  R5, 4              // Row 1
    LDI  R6, 14             // Row 2
    LDI  R7, 4              // Row 3
    LDI  R8, 0              // Row 4

    // Clear game status to 0 (playing)
    STORE R0, [R11 + 7]     // MMIO[0xFF17] = 0

RENDER_FRAME:
    // 1. Output all rows to LED MMIO
    STORE R4, [R11 + 0]     // 0xFF10: Row 0
    STORE R5, [R11 + 1]     // 0xFF11: Row 1
    STORE R6, [R11 + 2]     // 0xFF12: Row 2
    STORE R7, [R11 + 3]     // 0xFF13: Row 3
    STORE R8, [R11 + 4]     // 0xFF14: Row 4

    // 2. Output cursor coordinates: coord = (cur_y << 3) | cur_x
    SHL  R13, R2, 3         // cur_y << 3
    OR   R13, R13, R1       // (cur_y << 3) | cur_x
    STORE R13, [R11 + 5]    // 0xFF15: CURSOR

    // 3. Output move counter
    STORE R3, [R11 + 6]     // 0xFF16: MOVE_CNT

    // 4. Check Victory condition: all lights 0?
    OR   R14, R4, R5
    OR   R14, R14, R6
    OR   R14, R14, R7
    OR   R14, R14, R8
    CMP  R14, R0
    BNE  WAIT_INPUT         // If any light is on, continue playing

    // VICTORY! All lights are out!
    LDI  R14, 1
    STORE R14, [R11 + 7]    // 0xFF17: GAME_STAT = 1 (VICTORY!)

WAIT_INPUT:
    // Poll Keyboard Status at MMIO[0xFF02]
    LOAD R13, [R12 + 2]     // Read KEY_STAT
    CMP  R13, R0
    BEQ  WAIT_INPUT         // Wait for keypress

    // Read Key Data from MMIO[0xFF01]
    LOAD R13, [R12 + 1]     // Read KEY_DATA

    // --- Process Navigation & Actions ---

    // 1. Check Up: 'w' (119), 'W' (87), or code 1
    LDI  R14, 1
    CMP  R13, R14
    BEQ  MOVE_UP
    LDI  R14, 119           // 'w'
    CMP  R13, R14
    BEQ  MOVE_UP
    LDI  R14, 87            // 'W'
    CMP  R13, R14
    BEQ  MOVE_UP

    // 2. Check Down: 's' (115), 'S' (83), or code 2
    LDI  R14, 2
    CMP  R13, R14
    BEQ  MOVE_DOWN
    LDI  R14, 115           // 's'
    CMP  R13, R14
    BEQ  MOVE_DOWN
    LDI  R14, 83            // 'S'
    CMP  R13, R14
    BEQ  MOVE_DOWN

    // 3. Check Left: 'a' (97), 'A' (65), or code 3
    LDI  R14, 3
    CMP  R13, R14
    BEQ  MOVE_LEFT
    LDI  R14, 97            // 'a'
    CMP  R13, R14
    BEQ  MOVE_LEFT
    LDI  R14, 65            // 'A'
    CMP  R13, R14
    BEQ  MOVE_LEFT

    // 4. Check Right: 'd' (100), 'D' (68), or code 4
    LDI  R14, 4
    CMP  R13, R14
    BEQ  MOVE_RIGHT
    LDI  R14, 100           // 'd'
    CMP  R13, R14
    BEQ  MOVE_RIGHT
    LDI  R14, 68            // 'D'
    CMP  R13, R14
    BEQ  MOVE_RIGHT

    // 5. Check Action (Click / Toggle): Space (32), Enter (10/13), or code 5
    LDI  R14, 5
    CMP  R13, R14
    BEQ  DO_TOGGLE
    LDI  R14, 32            // ' '
    CMP  R13, R14
    BEQ  DO_TOGGLE
    LDI  R14, 10            // Enter (LF)
    CMP  R13, R14
    BEQ  DO_TOGGLE
    LDI  R14, 13            // Enter (CR)
    CMP  R13, R14
    BEQ  DO_TOGGLE

    // 6. Check Reset: 'r' (114), 'R' (82), or code 6
    LDI  R14, 6
    CMP  R13, R14
    BEQ  RESET_GAME
    LDI  R14, 114           // 'r'
    CMP  R13, R14
    BEQ  RESET_GAME
    LDI  R14, 82            // 'R'
    CMP  R13, R14
    BEQ  RESET_GAME

    // 7. Check Quit: 'q' (113), 'Q' (81), or code 7
    LDI  R14, 7
    CMP  R13, R14
    BEQ  DO_QUIT
    LDI  R14, 113           // 'q'
    CMP  R13, R14
    BEQ  DO_QUIT
    LDI  R14, 81            // 'Q'
    CMP  R13, R14
    BEQ  DO_QUIT

    // Unknown key -> back to polling
    JMP  WAIT_INPUT

MOVE_UP:
    CMP  R2, R0             // cur_y == 0?
    BEQ  RENDER_FRAME       // Cannot move up beyond boundary
    SUB  R2, R2, R15        // cur_y = cur_y - 1
    JMP  RENDER_FRAME

MOVE_DOWN:
    LDI  R14, 4
    CMP  R2, R14            // cur_y == 4?
    BEQ  RENDER_FRAME       // Cannot move down beyond boundary
    ADD  R2, R2, R15        // cur_y = cur_y + 1
    JMP  RENDER_FRAME

MOVE_LEFT:
    CMP  R1, R0             // cur_x == 0?
    BEQ  RENDER_FRAME       // Cannot move left beyond boundary
    SUB  R1, R1, R15        // cur_x = cur_x - 1
    JMP  RENDER_FRAME

MOVE_RIGHT:
    LDI  R14, 4
    CMP  R1, R14            // cur_x == 4?
    BEQ  RENDER_FRAME       // Cannot move right beyond boundary
    ADD  R1, R1, R15        // cur_x = cur_x + 1
    JMP  RENDER_FRAME

DO_TOGGLE:
    // 1. Increment move counter
    ADD  R3, R3, R15

    // 2. Base control word: param = (cur_y << 3) | cur_x
    SHL  R10, R2, 3         // cur_y << 3
    OR   R10, R10, R1       // R10 = (0 << 6) | (cur_y << 3) | cur_x (Row 0 param)

    // 3. Apply Hardware Acceleration CROSS_XOR for each row
    // Row 0
    CROSS_XOR R4, R4, R10

    // Row 1: add 64 to control word
    ADD  R10, R10, R9
    CROSS_XOR R5, R5, R10

    // Row 2: add 64 to control word
    ADD  R10, R10, R9
    CROSS_XOR R6, R6, R10

    // Row 3: add 64 to control word
    ADD  R10, R10, R9
    CROSS_XOR R7, R7, R10

    // Row 4: add 64 to control word
    ADD  R10, R10, R9
    CROSS_XOR R8, R8, R10

    // Loop back to render updated board
    JMP  RENDER_FRAME

DO_QUIT:
    HALT
