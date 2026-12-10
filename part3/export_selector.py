import joblib
from pathlib import Path

model = joblib.load("selector_model.joblib")
tree = model.tree_

lines = [
    "#pragma once",
    "#include <array>",
    "",
    "// Generated from selector_model.joblib",
    "// Feature order: arch_code, type_code, log_n,",
    "// record_width, ascending, descending, duplicate_rate",
    "",
    "inline const char* select_algorithm(",
    "    const std::array<float, 7>& x) {"
]

def emit(node, depth):
    indent = "    " * depth
    left = tree.children_left[node]
    right = tree.children_right[node]

    if left == right:
        label = model.classes_[tree.value[node][0].argmax()]
        lines.append(
            f'{indent}return "{label}";'
        )
        return

    feature = tree.feature[node]
    threshold = repr(float(tree.threshold[node]))

    lines.append(
        f"{indent}if (x[{feature}] <= {threshold}) {{"
    )

    emit(left, depth + 1)

    lines.append(f"{indent}}} else {{")

    emit(right, depth + 1)

    lines.append(f"{indent}}}")

emit(0, 1)

lines.append("}")

Path("selector.hpp").write_text(
    "\n".join(lines) + "\n"
)

print("Saved selector.hpp")
