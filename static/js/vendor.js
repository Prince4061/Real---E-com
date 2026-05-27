// Vendor dashboard script with stock management and Web Audio notifications

let audioCtx = null;
let alarmIntervalId = null;
let soundEnabled = false;
let displayedPendingOrderId = null; // Track which order is currently displayed in the modal

document.addEventListener("DOMContentLoaded", () => {
    // Initial fetch
    pollVendorOrders();
    // Poll every 8 seconds
    setInterval(pollVendorOrders, 8000);
});

// Enable Web Audio API on user click
function enableAudio() {
    try {
        window.AudioContext = window.AudioContext || window.webkitAudioContext;
        audioCtx = new AudioContext();
        soundEnabled = true;
        
        const pulse = document.getElementById("audio-pulse");
        const btn = document.getElementById("audio-toggle-btn");
        
        pulse.classList.remove("muted");
        pulse.classList.add("active");
        btn.innerText = "Sound Alerts Active";
        btn.disabled = true;
        btn.style.opacity = "0.7";
        
        // Play a quick test beep to verify audio is initialized
        playBeep(660, 0.1);
        setTimeout(() => playBeep(880, 0.15), 120);
    } catch (e) {
        console.error("Web Audio API not supported", e);
    }
}

function playBeep(freq, duration) {
    if (!audioCtx) return;
    if (audioCtx.state === 'suspended') {
        audioCtx.resume();
    }
    const osc = audioCtx.createOscillator();
    const gainNode = audioCtx.createGain();
    
    osc.type = "sine";
    osc.frequency.value = freq;
    
    gainNode.gain.setValueAtTime(0.2, audioCtx.currentTime);
    gainNode.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + duration);
    
    osc.connect(gainNode);
    gainNode.connect(audioCtx.destination);
    
    osc.start();
    osc.stop(audioCtx.currentTime + duration);
}

function triggerAlarm() {
    if (!soundEnabled || alarmIntervalId) return;
    
    const pulse = document.getElementById("audio-pulse");
    if (pulse) pulse.classList.add("playing");
    
    // Play alert double-beep every 1.5 seconds
    alarmIntervalId = setInterval(() => {
        playBeep(880, 0.15);
        setTimeout(() => playBeep(880, 0.15), 200);
    }, 1500);
}

function stopAlarm() {
    if (alarmIntervalId) {
        clearInterval(alarmIntervalId);
        alarmIntervalId = null;
    }
    const pulse = document.getElementById("audio-pulse");
    if (pulse) pulse.classList.remove("playing");
}

function toggleStock(productId) {
    fetch("/api/vendor/product/toggle", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({ product_id: productId })
    })
    .then(res => res.json())
    .then(data => {
        if (!data.success) {
            alert("Failed to toggle stock status");
        }
    })
    .catch(err => console.error("Stock toggle error:", err));
}

function pollVendorOrders() {
    fetch("/api/vendor/orders")
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                renderOrders(data.orders);
            }
        })
        .catch(err => console.error("Error polling vendor orders:", err));
}

function renderOrders(orders) {
    const container = document.getElementById("orders-list-container");
    if (!container) return;
    
    container.innerHTML = "";
    
    // Filter pending orders to trigger alert
    const pendingOrders = orders.filter(o => o.status === 'PENDING');
    document.getElementById("pending-count-badge").innerText = `${pendingOrders.length} Pending`;
    
    if (pendingOrders.length > 0) {
        triggerAlarm();
        // Trigger modal pop-up for the oldest pending order
        const oldestPending = pendingOrders[pendingOrders.length - 1];
        if (displayedPendingOrderId !== oldestPending.id) {
            displayedPendingOrderId = oldestPending.id;
            showNewOrderModal(oldestPending);
        }
    } else {
        stopAlarm();
        closeModal();
        displayedPendingOrderId = null;
    }
    
    if (orders.length === 0) {
        container.innerHTML = `
            <p style="color: var(--text-muted); text-align: center; padding: 3rem 0;">No active orders right now.</p>
        `;
        return;
    }
    
    orders.forEach(order => {
        const itemCard = document.createElement("div");
        itemCard.className = "glass-panel list-item-card";
        
        let actionsHtml = "";
        let otpHtml = "";
        
        if (order.status === 'PENDING') {
            actionsHtml = `
                <button class="btn-action accept" onclick="updateOrderStatus(${order.id}, 'accept')">Accept Order</button>
            `;
        } else if (order.status === 'ACCEPTED') {
            actionsHtml = `
                <button class="btn-action ready" onclick="updateOrderStatus(${order.id}, 'ready')">Mark as Ready (Generate OTP)</button>
            `;
        } else if (order.status === 'READY') {
            actionsHtml = `
                <span style="font-size: 0.8rem; color: var(--accent-emerald); font-weight:600; display:flex; align-items:center; gap:0.25rem;">
                    Awaiting Delivery Partner
                </span>
            `;
            otpHtml = `
                <div style="margin-top: 0.5rem; padding: 0.4rem 0.8rem; background: rgba(0, 242, 254, 0.1); border: 1px dashed var(--primary-cyan); border-radius: 8px; font-size: 0.85rem; display: flex; justify-content: space-between; align-items: center;">
                    <span style="color: var(--text-secondary)">Pickup OTP:</span>
                    <strong style="color: var(--primary-cyan); letter-spacing: 1px; font-size: 1.1rem;">${order.pickup_otp}</strong>
                </div>
            `;
        } else if (order.status === 'OUT_FOR_DELIVERY') {
            actionsHtml = `
                <span style="font-size: 0.8rem; color: var(--accent-pink); font-weight:600;">
                    Out for Delivery
                </span>
            `;
        }
        
        // Process products list
        let prodRows = "";
        order.items.forEach(it => {
            prodRows += `
                <div class="item-prod-row">
                    <span>${it.product_name} <strong>x ${it.quantity}</strong></span>
                    <span>₹${(it.price * it.quantity).toFixed(2)}</span>
                </div>
            `;
        });
        
        itemCard.innerHTML = `
            <div class="list-item-header">
                <div>
                    <span class="item-id">Order #${order.id}</span>
                    <span style="font-size: 0.75rem; color: var(--text-muted); margin-left: 0.5rem;">${order.created_at}</span>
                </div>
                <span class="item-status-badge ${order.status.toLowerCase()}">${order.status.replace(/_/g, ' ')}</span>
            </div>
            <div class="item-details">
                <div class="item-row">👤 <strong>Customer:</strong> ${order.customer_name} (${order.customer_phone})</div>
                <div class="item-row">📍 <strong>Deliver to:</strong> ${order.delivery_address}</div>
                <div class="item-products-list">
                    ${prodRows}
                </div>
                <div class="item-row" style="display:flex; justify-content:space-between; margin-top:0.5rem; font-weight:700; color: var(--text-primary);">
                    <span>Total Amount:</span>
                    <span>₹${order.total_amount.toFixed(2)}</span>
                </div>
                ${otpHtml}
            </div>
            <div class="item-actions">
                ${actionsHtml}
            </div>
        `;
        container.appendChild(itemCard);
    });
}

function showNewOrderModal(order) {
    const modal = document.getElementById("order-alert-modal");
    const desc = document.getElementById("modal-order-desc");
    const acceptBtn = document.getElementById("modal-accept-btn");
    
    desc.innerHTML = `Customer <strong>${order.customer_name}</strong> has placed order <strong>#${order.id}</strong> of <strong>₹${order.total_amount.toFixed(2)}</strong>.`;
    acceptBtn.onclick = () => {
        updateOrderStatus(order.id, 'accept');
        closeModal();
    };
    
    modal.classList.add("active");
}

function closeModal() {
    const modal = document.getElementById("order-alert-modal");
    if (modal) modal.classList.remove("active");
}

function updateOrderStatus(orderId, action) {
    fetch("/api/vendor/order/update", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            order_id: orderId,
            action: action
        })
    })
    .then(res => res.json())
    .then(data => {
        if (data.success) {
            pollVendorOrders();
        } else {
            alert("Failed to update order status: " + data.message);
        }
    })
    .catch(err => console.error("Error updating order status:", err));
}
