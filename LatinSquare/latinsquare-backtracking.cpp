#include <iostream>
#include <vector>
#include <cmath>

class LatinSquare {
private:
    int dimension;
    int totalElements;
    std::vector<int> square;
    std::vector<int> checked;

public:
    LatinSquare(int size) : dimension(size), totalElements(size* size), square(totalElements, 0), checked(size, 0) {}

    int getDimension() const {
        return dimension;
    }

    std::vector<int>& getSquare() {
        return square;
    }

    void displaySquareAsGrid() const {
        std::cout << "\n\nLatin Square:\n";
        for (int i = 0; i < totalElements; i += dimension) {
            std::cout << "\n";
            for (int j = i; j < i + dimension; ++j) {
                std::cout << square[j] << " ";
            }
        }
        std::cout << std::endl;
    }

    int getRow(int index) const {
        return std::ceil(static_cast<double>(index + 1) / dimension) - 1;
    }

    int getColumn(int index) const {
        return index % dimension;
    }

    int getIndex(int row, int column) const {
        return row * dimension + column;
    }

    static bool isLatinValid(const LatinSquare& squareInstance, int index) {
        for (int i = 0; i < squareInstance.totalElements - 1; ++i) {
            int compareRow = squareInstance.getRow(i);
            int compareCol = squareInstance.getColumn(i);

            if (squareInstance.getRow(index) == compareRow || squareInstance.getColumn(index) == compareCol) {
                if (squareInstance.square[index] == squareInstance.square[squareInstance.getIndex(compareRow, compareCol)] && index != i) {
                    return false;
                }
            }
        }
        return true;
    }

    LatinSquare getTempsquareWithChangedValue(int value, int index) const {
        LatinSquare tempsquare(dimension);
        tempsquare.square = square;
        tempsquare.square[index] = value;
        return tempsquare;
    }

    void resetChecked() {
        std::fill(checked.begin(), checked.end(), 0);
    }

    std::vector<int>& getChecked() {
        return checked;
    }
};

bool backtracking(int index, LatinSquare& square) {
    square.displaySquareAsGrid();

    if (index == square.getSquare().size()) {
        return true;
    }

    for (int i = 1; i <= square.getDimension(); ++i) {
        if (LatinSquare::isLatinValid(square.getTempsquareWithChangedValue(i, index), index)) {
            square.getSquare()[index] = i;

            if (backtracking(index + 1, square)) {
                return true;
            }
        }
    }


    square.getSquare()[index] = 0;
    return false;
}


int main() {
    int n;

    std::cout << "Enter n: ";
    std::cin >> n;

    LatinSquare sq(n);

    if (backtracking(0, sq)) {
        std::cout << "Latin Square found using backtracking:\n";
        sq.displaySquareAsGrid();
    }
    else {
        std::cout << "No solution found using backtracking.\n";
    }
  return 0;
}
