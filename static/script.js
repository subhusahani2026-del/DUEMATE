console.log("DueMate script.js loaded - VERSION 2");


// ==========================================
// THEME TOGGLE
// ==========================================

const themeButton = document.getElementById("themeToggle");

const savedTheme = localStorage.getItem("duemate-theme");

if (savedTheme === "light") {
    document.body.classList.add("light");
}

function updateButton() {
    if (!themeButton) return;

    themeButton.textContent =
        document.body.classList.contains("light")
            ? "Switch to dark mode"
            : "Switch to light mode";
}

updateButton();

if (themeButton) {
    themeButton.addEventListener("click", () => {
        document.body.classList.toggle("light");

        const theme = document.body.classList.contains("light")
            ? "light"
            : "dark";

        localStorage.setItem("duemate-theme", theme);
        updateButton();
    });
}


// ==========================================
// DUE MATE STICKER STUDIO
// ==========================================

const stickerForm = document.getElementById("stickerForm");
const stickerWall = document.getElementById("stickerWall");
const stickerText = document.getElementById("stickerText");
const stickerStyle = document.getElementById("stickerStyle");

let stickers = [];

try {
    stickers = JSON.parse(
        localStorage.getItem("duemateStickers")
    ) || [];

    if (!Array.isArray(stickers)) {
        stickers = [];
    }
} catch (error) {
    stickers = [];
}

function saveStickers() {
    localStorage.setItem(
        "duemateStickers",
        JSON.stringify(stickers)
    );
}

function renderStickers() {
    if (!stickerWall) return;

    stickerWall.innerHTML = "";

    if (stickers.length === 0) {
        stickerWall.innerHTML =
            '<div class="empty-stickers">✨ Your creative wall is waiting for its first sticker!</div>';
        return;
    }

    stickers.forEach((sticker, index) =>  {
        const item = document.createElement("div");

        item.className = `sticker ${sticker.color}`;
        item.draggable = true;
        item.dataset.index = index;

        const message = document.createElement("div");
        message.textContent = sticker.text;

        const remove = document.createElement("button");
        remove.className = "sticker-delete";
        remove.type = "button";
        remove.textContent = "×";
        remove.setAttribute("aria-label", "Delete sticker");

        remove.addEventListener("click", () => {
            stickers.splice(index, 1);
            saveStickers();
            renderStickers();
        });

        item.appendChild(remove);
        item.appendChild(message);

        // Drag sticker
        item.addEventListener("dragstart", event => {
            event.dataTransfer.setData("text/plain", index);
        });

        item.addEventListener("dragover", event => {
            event.preventDefault();
        });

        // Drop sticker
        item.addEventListener("drop", event => {
            event.preventDefault();

            const from = Number(
                event.dataTransfer.getData("text/plain")
            );

            const to = Number(item.dataset.index);

            if (
                Number.isInteger(from) &&
                from >= 0 &&
                from < stickers.length &&
                to >= 0 &&
                to < stickers.length &&
                from !== to
            ) {
                const moved = stickers.splice(from, 1)[0];
                stickers.splice(to, 0, moved);

                saveStickers();
                renderStickers();
            }
        });

        stickerWall.appendChild(item);
    });
}

// Add sticker
if (stickerForm && stickerText && stickerStyle) {
    stickerForm.addEventListener("submit", event => {
        event.preventDefault();

        const message = stickerText.value.trim();

        if (!message) return;

        stickers.push({
            text: message,
            color: stickerStyle.value
        });

        saveStickers();
        renderStickers();

        stickerForm.reset();
        stickerText.focus();
    });
}

renderStickers();


// ==========================================
// SIDEBAR TOGGLE - NORMAL CTRL + B
// ==========================================

const sidebarToggle = document.getElementById("sidebarToggle");
const appLayout = document.querySelector(".app-layout");

function toggleSidebar() {
    if (!sidebarToggle || !appLayout) {
        console.error("DueMate sidebar elements not found.");
        return;
    }

    appLayout.classList.toggle("sidebar-hidden");

    const isVisible =
        !appLayout.classList.contains("sidebar-hidden");

    sidebarToggle.setAttribute(
        "aria-expanded",
        String(isVisible)
    );

    sidebarToggle.title = isVisible
        ? "Hide Sidebar (Ctrl+B)"
        : "Show Sidebar (Ctrl+B)";
}

// Sidebar button click
if (sidebarToggle && appLayout) {
    sidebarToggle.addEventListener("click", toggleSidebar);
}

// Keyboard shortcut: CTRL + B
window.addEventListener("keydown", function(event) {

    if (
        event.ctrlKey &&
        !event.shiftKey &&
        !event.altKey &&
        !event.metaKey &&
        event.code === "KeyB"
    ) {
        event.preventDefault();
        event.stopImmediatePropagation();

        if (!event.repeat) {
            toggleSidebar();
        }
    }

}, true);