// うたかた帳の画面の動き(12/28 追加)
// ここに書くのは「あると使いやすくなる動き」だけ。
// 入力のチェックや「自分のものだけ見える」守りは、サーバー(Python)でしている。
// (Spring Boot でも、画面の動きは JavaScript、チェックと守りは Java、と分けるのと同じ考え方)

// DOMContentLoaded:HTML を全部読みこんでから動かす(まだない部品を探さないように)
document.addEventListener("DOMContentLoaded", () => {
    setUpLevelPickers();
    setUpPickerSummaries();
});


// ===== 1. 気持ちの大きさ:押すたびに、見本の泡の大きさと「○○の大きさ」を変える =====
function setUpLevelPickers() {
    // data-level-picker がついている部品を、全部探す(画面に1つとは限らないため)
    document.querySelectorAll("[data-level-picker]").forEach((picker) => {
        const form = picker.closest("form");                       // この部品が入っているフォーム
        const sizes = JSON.parse(picker.dataset.sizes);             // 大きさ → 泡の直径(px)
        const bubble = picker.querySelector("[data-level-bubble]");
        const valueText = picker.querySelector("[data-level-value]");
        const moodText = picker.querySelector("[data-level-mood]");

        const update = () => {
            // 選ばれている大きさ → 見本の泡の大きさと、数字を変える
            const level = picker.querySelector('input[name="level"]:checked');
            if (level) {
                const diameter = sizes[level.value];
                bubble.style.width = `${diameter}px`;
                bubble.style.height = `${diameter}px`;
                valueText.textContent = level.value;
            }
            // 選ばれている気持ち → 「○○の大きさ」の文字と、見本の泡の色を変える
            const mood = form.querySelector('input[name="mood"]:checked');
            if (mood) {
                moodText.textContent = `「${mood.value}」`;
                bubble.className = `bubble level-preview-bubble ${mood.dataset.group}`;
            }
        };

        // フォームの中で、何かが選ばれるたびに update を動かす
        form.addEventListener("change", update);
        update();   // 最初にも1回動かす(エラーで戻ってきたときなど、もう選んであることがあるため)
    });
}


// ===== 2. 自分の教えの「合う気持ち」:選んでいる気持ちを、押すたびに一覧で見せる =====
function setUpPickerSummaries() {
    document.querySelectorAll("[data-picker-summary]").forEach((summary) => {
        const picker = summary.closest(".mood-picker");

        const update = () => {
            // ✓が入っている気持ちを全部集めて、「・」でつなぐ
            const names = [...picker.querySelectorAll(".mood-panel input:checked")].map((input) => input.value);
            summary.textContent = `選んでいる気持ち:${names.length ? names.join("・") : "まだありません"}`;
        };

        picker.addEventListener("change", update);
        update();
    });
}
