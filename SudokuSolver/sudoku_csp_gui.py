"""GUI (PyQt5) for the Sudoku Solver. All the logic (model, objective function, algorithms) comes from
sudoku_csp_solver.py; this file only builds the window."""
import sys

from PyQt5.QtCore import QRegExp, Qt
from PyQt5.QtGui import QRegExpValidator
from PyQt5.QtWidgets import (QApplication, QComboBox, QGridLayout, QHBoxLayout, QLabel, QLineEdit,
                             QMessageBox, QPushButton, QVBoxLayout, QWidget)

from sudoku_csp_solver import (ALGORITHMS, LEVELS, N, conflicting_cells, generate_sudoku, is_solved,
                               objective)


def cell_style(r, c, given, conflict):
    """Given cells are grey and bold, conflicting cells are red; 3x3 boxes are separated by thick lines."""
    top = 3 if r % 3 == 0 else 1
    left = 3 if c % 3 == 0 else 1
    bottom = 3 if r == N - 1 else 1
    right = 3 if c == N - 1 else 1
    return (f"font-size: 20px; background: {'#dddddd' if given else 'white'};"
            f"color: {'red' if conflict else 'black'}; font-weight: {'bold' if given else 'normal'};"
            f"border-style: solid; border-color: black;"
            f"border-width: {top}px {right}px {bottom}px {left}px;")


class SudokuApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Sudoku Solver")
        self.puzzle = generate_sudoku("Easy")
        self.solver_note = ""

        # 9x9 grid of cells that only accept the digits 1-9
        grid = QGridLayout()
        grid.setSpacing(0)
        self.cells = [[QLineEdit() for _ in range(N)] for _ in range(N)]
        for r in range(N):
            for c in range(N):
                cell = self.cells[r][c]
                cell.setFixedSize(46, 46)
                cell.setAlignment(Qt.AlignCenter)
                cell.setValidator(QRegExpValidator(QRegExp("[1-9]")))
                cell.textChanged.connect(self.refresh)
                grid.addWidget(cell, r, c)

        level_buttons = QHBoxLayout()
        for level in LEVELS:
            button = QPushButton(f"Generate {level}")
            button.clicked.connect(lambda _, lvl=level: self.new_puzzle(lvl))
            level_buttons.addWidget(button)

        self.algorithm = QComboBox()
        self.algorithm.addItems(list(ALGORITHMS))
        solve_button = QPushButton("Solve")
        solve_button.clicked.connect(self.solve)
        check_button = QPushButton("Check")
        check_button.clicked.connect(self.check)
        reset_button = QPushButton("Reset")
        reset_button.clicked.connect(lambda: self.load(self.puzzle))
        action_buttons = QHBoxLayout()
        for widget in (self.algorithm, solve_button, check_button, reset_button):
            action_buttons.addWidget(widget)

        self.status = QLabel()
        self.status.setAlignment(Qt.AlignCenter)

        layout = QVBoxLayout(self)
        layout.addLayout(grid)
        layout.addWidget(self.status)
        layout.addLayout(level_buttons)
        layout.addLayout(action_buttons)
        self.load(self.puzzle)

    def get_board(self):
        return [[int(cell.text()) if cell.text() else 0 for cell in row] for row in self.cells]

    def load(self, puzzle):
        """Show a puzzle: the given cells are read-only, the others are empty and editable."""
        self.puzzle = puzzle
        self.solver_note = ""
        for r in range(N):
            for c in range(N):
                cell = self.cells[r][c]
                cell.setReadOnly(puzzle[r][c] != 0)
                cell.setText(str(puzzle[r][c]) if puzzle[r][c] else "")
        self.refresh()

    def new_puzzle(self, level):
        self.load(generate_sudoku(level))

    def refresh(self):
        """After every change: colour the conflicts red and recompute the objective function f(B)."""
        board = self.get_board()
        bad = conflicting_cells(board)
        for r in range(N):
            for c in range(N):
                self.cells[r][c].setStyleSheet(cell_style(r, c, self.puzzle[r][c] != 0, (r, c) in bad))
        self.status.setText(f"f(B) = {objective(board)}   {self.solver_note}")

    def solve(self):
        result = ALGORITHMS[self.algorithm.currentText()](self.puzzle)
        if result.solution is None:
            QMessageBox.critical(self, "Error", f"{result.algorithm}: {result.status}")
            return
        for r in range(N):
            for c in range(N):
                self.cells[r][c].setText(str(result.solution[r][c]))
        self.solver_note = (f"| {result.algorithm}: {result.nodes} states expanded, "
                            f"{result.dead_ends} dead ends, {result.seconds * 1000:.1f} ms")
        self.refresh()

    def check(self):
        board = self.get_board()
        if is_solved(board):
            QMessageBox.information(self, "Success", "Congratulations! The solution is correct!")
        elif conflicting_cells(board):
            QMessageBox.warning(self, "Incorrect", "There are conflicts (shown in red).")
        else:
            QMessageBox.warning(self, "Incomplete", "No conflicts so far, but the board is not complete yet.")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = SudokuApp()
    window.show()
    sys.exit(app.exec_())
