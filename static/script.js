// Client-side chat logic for Food Ordering AI Agent

document.addEventListener("DOMContentLoaded", () => {
    fetchSessionDetails();
});

let isWaitingForReply = false;

async function fetchSessionDetails() {
    try {
        const res = await fetch("/api/session");
        if (res.ok) {
            const data = await res.json();
            updateCartUI(data.cart, data.currency_symbol || "₹");
            if (data.session_id) {
                const badge = document.getElementById("session-id-display");
                if (badge) {
                    badge.innerText = data.session_id.substring(0, 8) + "...";
                }
            }
        }
    } catch (e) {
        console.error("Failed to fetch session details:", e);
    }
}

function updateCartUI(cart, currencySymbol = "₹") {
    if (!cart) return;

    const countElem = document.getElementById("header-cart-count");
    const totalElem = document.getElementById("header-cart-total");
    const drawerContent = document.getElementById("drawer-cart-content");
    const drawerFooter = document.getElementById("drawer-cart-footer");
    const drawerSubtotal = document.getElementById("drawer-subtotal");

    const totalCount = cart.item_count || 0;
    const totalAmount = (cart.total_amount || 0).toFixed(2);

    if (countElem) countElem.innerText = totalCount;
    if (totalElem) totalElem.innerText = `${currencySymbol}${totalAmount}`;

    if (drawerContent && drawerFooter) {
        if (!cart.items || cart.items.length === 0) {
            drawerContent.innerHTML = `<p class="empty-cart-text">Your cart is currently empty.</p>`;
            drawerFooter.style.display = "none";
        } else {
            let html = "";
            cart.items.forEach(item => {
                html += `
                    <div class="cart-item-card">
                        <div>
                            <strong>${item.name}</strong>
                            <div style="font-size: 11px; color: #94a3b8;">${currencySymbol}${item.unit_price.toFixed(2)} each</div>
                        </div>
                        <div style="text-align: right;">
                            <div>× ${item.quantity}</div>
                            <div style="font-weight: 600; color: #f97316;">${currencySymbol}${item.subtotal.toFixed(2)}</div>
                        </div>
                    </div>
                `;
            });
            drawerContent.innerHTML = html;
            drawerSubtotal.innerText = `${currencySymbol}${totalAmount}`;
            drawerFooter.style.display = "flex";
        }
    }
}

function toggleCartDrawer() {
    const drawer = document.getElementById("cart-drawer");
    if (drawer) {
        drawer.classList.toggle("open");
    }
}

function sendQuickPrompt(promptText) {
    const input = document.getElementById("user-input");
    if (input) {
        input.value = promptText;
        handleFormSubmit(new Event("submit"));
    }
}

async function handleFormSubmit(event) {
    event.preventDefault();
    if (isWaitingForReply) return;

    const inputElem = document.getElementById("user-input");
    const userText = inputElem.value.trim();
    if (!userText) return;

    // Clear input
    inputElem.value = "";

    // Append user message
    appendMessage("user", userText);

    // Show typing indicator
    showTyping(true);
    isWaitingForReply = true;

    try {
        const response = await fetch("/chat", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify({ message: userText }),
        });

        const data = await response.json();
        showTyping(false);
        isWaitingForReply = false;

        if (response.ok) {
            appendMessage("assistant", data.reply, data.card_type, data.card_data, data.currency_symbol);
            if (data.cart) {
                updateCartUI(data.cart, data.currency_symbol || "₹");
            }
        } else {
            appendMessage(
                "assistant",
                data.error || "Sorry, an error occurred while communicating with the assistant."
            );
        }
    } catch (error) {
        showTyping(false);
        isWaitingForReply = false;
        console.error("Chat error:", error);
        appendMessage("assistant", "Sorry, could not connect to the server. Please check your connection.");
    }
}

function appendMessage(sender, text, cardType = null, cardData = null, currencySymbol = "₹") {
    const chatMessages = document.getElementById("chat-messages");
    if (!chatMessages) return;

    const messageDiv = document.createElement("div");
    messageDiv.className = `message ${sender}-message`;

    const avatarDiv = document.createElement("div");
    avatarDiv.className = "avatar";
    avatarDiv.innerText = sender === "user" ? "👤" : "🤖";

    const contentDiv = document.createElement("div");
    contentDiv.className = "message-content";

    // Format bold and linebreaks
    const formattedText = text
        .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
        .replace(/\n/g, "<br>");
    contentDiv.innerHTML = `<p>${formattedText}</p>`;

    // Append structured card if present
    if (cardType === "cart" && cardData && cardData.items && cardData.items.length > 0) {
        const cardElem = document.createElement("div");
        cardElem.className = "ui-card";
        let itemsHtml = cardData.items.map(item => `
            <div class="card-item-row">
                <span>${item.name} × ${item.quantity}</span>
                <span>${currencySymbol}${item.subtotal.toFixed(2)}</span>
            </div>
        `).join("");

        cardElem.innerHTML = `
            <div class="ui-card-header">
                <span>🛒 Live Cart Summary</span>
                <span>${cardData.item_count} items</span>
            </div>
            <div class="ui-card-body">
                ${itemsHtml}
                <div class="card-total-row">
                    <span>Total Amount</span>
                    <span>${currencySymbol}${cardData.total_amount.toFixed(2)}</span>
                </div>
            </div>
        `;
        contentDiv.appendChild(cardElem);
    }

    messageDiv.appendChild(avatarDiv);
    messageDiv.appendChild(contentDiv);
    chatMessages.appendChild(messageDiv);

    // Scroll to bottom
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function showTyping(show) {
    const indicator = document.getElementById("typing-indicator");
    const chatMessages = document.getElementById("chat-messages");
    if (indicator) {
        indicator.style.display = show ? "flex" : "none";
    }
    if (chatMessages && show) {
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }
}
