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

bool depthLimitedSearch(LatinSquare& square, int depthLimit,
    std::vector<std::vector<bool>>& rowUsed,
    std::vector<std::vector<bool>>& colUsed) {
    int dimension = square.getDimension();
    auto& grid = square.getSquare();

    int index = -1;
    int minOptions = dimension + 1;
    for (int i = 0; i < grid.size(); ++i) {
        if (grid[i] == 0) {
            int row = square.getRow(i);
            int col = square.getColumn(i);
            int options = 0;
            for (int val = 1; val <= dimension; ++val) {
                if (!rowUsed[row][val] && !colUsed[col][val]) {
                    ++options;
                }
            }
            if (options < minOptions) {
                minOptions = options;
                index = i;
                if (minOptions == 1) break;
            }
        }
    }

    if (index == -1) {
        square.displaySquareAsGrid();
        return true;
    }

    if (depthLimit <= 0) {
        return false;
    }

    int row = square.getRow(index);
    int col = square.getColumn(index);

    for (int val = 1; val <= dimension; ++val) {
        if (!rowUsed[row][val] && !colUsed[col][val]) {

            grid[index] = val;
            rowUsed[row][val] = true;
            colUsed[col][val] = true;

            if (depthLimitedSearch(square, depthLimit - 1, rowUsed, colUsed)) {
                return true;
            }

            grid[index] = 0;
            rowUsed[row][val] = false;
            colUsed[col][val] = false;
        }
    }

    return false;
}

bool iterativeDeepeningDFS(LatinSquare& square) {
    int dimension = square.getDimension();

    std::vector<std::vector<bool>> rowUsed(dimension, std::vector<bool>(dimension + 1, false));
    std::vector<std::vector<bool>> colUsed(dimension, std::vector<bool>(dimension + 1, false));

    auto& grid = square.getSquare();
    for (int i = 0; i < grid.size(); ++i) {
        if (grid[i] != 0) {
            int row = square.getRow(i);
            int col = square.getColumn(i);
            rowUsed[row][grid[i]] = true;
            colUsed[col][grid[i]] = true;
        }
    }

    for (int depth = 1; depth <= grid.size(); ++depth) {
        std::cout << "\nTrying with depth limit: " << depth << std::endl;

        if (depthLimitedSearch(square, depth, rowUsed, colUsed)) {
            return true;
        }
    }

    return false; 
}
int main() {
    int n;

    std::cout << "Enter n: ";
    std::cin >> n;

    LatinSquare sq(n);

    if (iterativeDeepeningDFS(sq)) {
        std::cout << "Latin Square found using IDDFS:\n";
        sq.displaySquareAsGrid();
    }
    else {
        std::cout << "No solution found using IDDFS.\n";
    }

    return 0;
}
