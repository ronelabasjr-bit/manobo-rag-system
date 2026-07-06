// ================= GLOBAL =================
let selectedCategory = "Dictionary";  // 🔥 IMPORTANT FIX

// ================= CATEGORY CLICK =================
document.querySelectorAll(".cat").forEach(btn => {
    btn.addEventListener("click", () => {
        document.querySelectorAll(".cat").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        selectedCategory = btn.innerText.trim();
        console.log("Selected category:", selectedCategory); // DEBUG
    });
});

// ================= SEND MESSAGE =================
async function sendMessage() {
    const input = document.getElementById("userInput");
    const chatBox = document.getElementById("chatBox");
    const loader = document.getElementById("loader");

    const msg = input.value.trim();
    if (!msg) return;

    // USER MESSAGE
    const uDiv = document.createElement("div");
    uDiv.className = "msg user";
    uDiv.innerText = msg;
    chatBox.insertBefore(uDiv, loader);

    input.value = "";
    loader.style.display = "block";

    try {
        const res = await fetch("/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                message: msg,
                category: selectedCategory   // 🔥 IMPORTANT
            })
        });

        // 🔥 DEBUG: see raw response
        const data = await res.json();
        console.log("SERVER RESPONSE:", data);

        loader.style.display = "none";

        // 🔥 SAFETY CHECK
        let responseText = data.response;
        if (!responseText || responseText.trim() === "") {
            responseText = "⚠️ No response received.";
        }

        // BOT MESSAGE
        const bDiv = document.createElement("div");
        bDiv.className = "msg bot";
        bDiv.innerHTML = responseText;
        chatBox.insertBefore(bDiv, loader);

        // ================= IMAGE DISPLAY =================
        if (data.images && data.images.length > 0) {

            const gallery = document.createElement("div");
            gallery.className = "image-gallery";

            data.images.forEach(src => {

                const item = document.createElement("div");
                item.className = "image-item";

                const img = document.createElement("img");
                img.src = src;

                img.onclick = () => openModal(src);

                item.appendChild(img);
                gallery.appendChild(item);
            });

            chatBox.insertBefore(gallery, loader);
        }

        chatBox.scrollTop = chatBox.scrollHeight;

    } catch (e) {
        console.error("ERROR:", e);
        loader.style.display = "none";

        // 🔥 show error in UI
        const errDiv = document.createElement("div");
        errDiv.className = "msg bot";
        errDiv.innerText = "⚠️ Error connecting to server.";
        chatBox.insertBefore(errDiv, loader);
    }
}

// ================= CLEAR CHAT =================
function clearChat() {
    const chatBox = document.getElementById("chatBox");
    const loader = document.getElementById("loader");

    chatBox.innerHTML = "";
    chatBox.appendChild(loader);
    loader.style.display = "none";

    const welcome = document.createElement("div");
    welcome.className = "msg bot";
    welcome.innerText = "Nalimpyohan na ang chat.";
    chatBox.insertBefore(welcome, loader);
}

// ================= ENTER KEY =================
document.getElementById("userInput").addEventListener("keypress", (e) => {
    if (e.key === "Enter") sendMessage();
});

// ================= MODAL FUNCTIONS =================
function openModal(src) {
    const modal = document.getElementById("imgModal");
    const modalImg = document.getElementById("modalImg");

    modal.style.display = "flex";
    modalImg.src = src;
}

function closeModal() {
    document.getElementById("imgModal").style.display = "none";
}

function openAbout() {
    document.getElementById("aboutModal").style.display = "flex";
}

function closeAbout() {
    document.getElementById("aboutModal").style.display = "none";
}