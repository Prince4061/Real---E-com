// Delivery dashboard job management & OTP verification processes

let activeTargetOrderId = null;

document.addEventListener("DOMContentLoaded", () => {
    // Initial fetch
    pollDeliveryJobs();
    // Poll every 8 seconds
    setInterval(pollDeliveryJobs, 8000);
});

function pollDeliveryJobs() {
    fetch("/api/delivery/jobs")
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                renderJobs(data.available_jobs, data.my_jobs);
            }
        })
        .catch(err => console.error("Error polling jobs:", err));
}

function renderJobs(available, active) {
    // Render Available Pool
    const poolContainer = document.getElementById("available-jobs-container");
    const countBadge = document.getElementById("jobs-count-badge");
    
    if (poolContainer) {
        poolContainer.innerHTML = "";
        countBadge.innerText = `${available.length} Jobs`;
        
        if (available.length === 0) {
            poolContainer.innerHTML = `
                <p style="color: var(--text-muted); text-align: center; padding: 2rem 0;">No stores have ready orders right now.</p>
            `;
        } else {
            available.forEach(job => {
                const card = document.createElement("div");
                card.className = "glass-panel list-item-card";
                
                let prodList = job.items.map(it => `${it.product_name} (x${it.quantity})`).join(", ");
                
                card.innerHTML = `
                    <div class="list-item-header">
                        <span class="item-id">Order #${job.id}</span>
                        <span class="item-status-badge ready">READY FOR PICKUP</span>
                    </div>
                    <div class="item-details">
                        <div class="item-row">🏪 <strong>Store:</strong> ${job.shop_name} (${job.shop_category})</div>
                        <div class="item-row">📍 <strong>Delivery Area:</strong> ${job.delivery_address}</div>
                        <div class="item-row">🛍️ <strong>Items:</strong> ${prodList}</div>
                        <div class="item-row" style="margin-top:0.5rem; font-weight:700; color: var(--primary-cyan)">Cash to Collect: ₹${job.total_amount.toFixed(2)}</div>
                    </div>
                    <div class="item-actions">
                        <button class="btn-action claim" onclick="claimJob(${job.id})">Claim Delivery</button>
                    </div>
                `;
                poolContainer.appendChild(card);
            });
        }
    }
    
    // Render Active Deliveries
    const activeContainer = document.getElementById("active-deliveries-container");
    if (activeContainer) {
        activeContainer.innerHTML = "";
        
        if (active.length === 0) {
            activeContainer.innerHTML = `
                <p style="color: var(--text-muted); text-align: center; padding: 2rem 0;">You have no active shipments right now.<br>Claim a job from the pool!</p>
            `;
        } else {
            active.forEach(job => {
                const card = document.createElement("div");
                card.className = "glass-panel list-item-card";
                
                let actionsHtml = "";
                if (job.status === 'READY') {
                    actionsHtml = `
                        <button class="btn-action ready" onclick="openOTPModal('pickup-otp-modal', ${job.id})">Verify Pickup OTP</button>
                    `;
                } else if (job.status === 'OUT_FOR_DELIVERY') {
                    actionsHtml = `
                        <button class="btn-action claim" style="background: var(--grad-purple); color: white;" onclick="openOTPModal('delivery-otp-modal', ${job.id})">Verify Delivery OTP</button>
                    `;
                }
                
                let prodList = job.items.map(it => `${it.product_name} (x${it.quantity})`).join(", ");
                
                card.innerHTML = `
                    <div class="list-item-header">
                        <span class="item-id">Order #${job.id}</span>
                        <span class="item-status-badge ${job.status.toLowerCase()}">${job.status.replace(/_/g, ' ')}</span>
                    </div>
                    <div class="item-details">
                        <div class="item-row">🏪 <strong>Pickup Store:</strong> ${job.shop_name}</div>
                        <div class="item-row">👤 <strong>Customer:</strong> ${job.customer_name} (${job.customer_phone})</div>
                        <div class="item-row">📍 <strong>Delivery Address:</strong> ${job.delivery_address}</div>
                        <div class="item-row">🛍️ <strong>Items:</strong> ${prodList}</div>
                        <div class="item-row" style="margin-top:0.5rem; font-weight:700; color: var(--primary-cyan)">Collect Amount: ₹${job.total_amount.toFixed(2)}</div>
                    </div>
                    <div class="item-actions">
                        ${actionsHtml}
                    </div>
                `;
                activeContainer.appendChild(card);
            });
        }
    }
}

function claimJob(orderId) {
    fetch("/api/delivery/claim", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({ order_id: orderId })
    })
    .then(res => res.json())
    .then(data => {
        if (data.success) {
            pollDeliveryJobs();
        } else {
            alert(data.message);
        }
    })
    .catch(err => console.error("Claim error:", err));
}

function openOTPModal(modalId, orderId) {
    activeTargetOrderId = orderId;
    
    // Clear inputs in the target modal
    const prefix = modalId === 'pickup-otp-modal' ? 'p-otp' : 'd-otp';
    for (let i = 1; i <= 4; i++) {
        const inp = document.getElementById(`${prefix}-${i}`);
        if (inp) inp.value = "";
    }
    
    const modal = document.getElementById(modalId);
    if (modal) modal.classList.add("active");
    
    // Auto focus first input
    const firstInput = document.getElementById(`${prefix}-1`);
    if (firstInput) firstInput.focus();
}

function closeModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) modal.classList.remove("active");
    activeTargetOrderId = null;
}

// Auto jumps between single char inputs for speed
function focusNext(current, nextId) {
    if (current.value.length >= 1 && nextId) {
        document.getElementById(nextId).focus();
    }
}

function submitPickupOTP() {
    if (!activeTargetOrderId) return;
    
    let otp = "";
    for (let i = 1; i <= 4; i++) {
        const char = document.getElementById(`p-otp-${i}`).value;
        otp += char;
    }
    
    if (otp.length < 4) {
        alert("Please enter all 4 digits.");
        return;
    }
    
    fetch("/api/delivery/verify-pickup", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            order_id: activeTargetOrderId,
            pickup_otp: otp
        })
    })
    .then(res => res.json())
    .then(data => {
        if (data.success) {
            closeModal('pickup-otp-modal');
            pollDeliveryJobs();
        } else {
            alert("Pickup failed: " + data.message);
        }
    })
    .catch(err => console.error("Pickup verification error:", err));
}

function submitDeliveryOTP() {
    if (!activeTargetOrderId) return;
    
    let otp = "";
    for (let i = 1; i <= 4; i++) {
        const char = document.getElementById(`d-otp-${i}`).value;
        otp += char;
    }
    
    if (otp.length < 4) {
        alert("Please enter all 4 digits.");
        return;
    }
    
    fetch("/api/delivery/verify-delivery", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            order_id: activeTargetOrderId,
            delivery_otp: otp
        })
    })
    .then(res => res.json())
    .then(data => {
        if (data.success) {
            closeModal('delivery-otp-modal');
            pollDeliveryJobs();
        } else {
            alert("Delivery verification failed: " + data.message);
        }
    })
    .catch(err => console.error("Delivery verification error:", err));
}
