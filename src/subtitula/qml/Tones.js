.pragma library
// From blue to violet to pink
var list = ["#5b8def", "#8f7be8", "#c46fc0", "#e8798c"];

function at(f) {
    const x = Math.max(0, Math.min(0.999, f)) * 3, i = Math.floor(x), k = x - i;
    const a = Qt.color(list[i]), b = Qt.color(list[i + 1]);
    return Qt.rgba(a.r + (b.r - a.r) * k, a.g + (b.g - a.g) * k, a.b + (b.b - a.b) * k, 1);
}
