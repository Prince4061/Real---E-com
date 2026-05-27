// Customer shopping cart management for exclusive shops

let cart = {
    shopId: null,
    items: {} // key: productId, value: { name, price, quantity }
};

// Initialize cart from localStorage on page load
document.addEventListener("DOMContentLoaded", () => {
    loadCart();
    renderCart();
});

function loadCart() {
    const savedCart = localStorage.getItem("hyperlocal_cart");
    if (savedCart) {
        try {
            const parsed = JSON.parse(savedCart);
            // In monopolistic model, check if cart belongs to the current shop
            if (parsed.shopId === currentShopId) {
                cart = parsed;
            } else {
                // Clear cart if transitioning to another shop
                clearCart();
            }
        } catch (e) {
            console.error("Error parsing cart", e);
            clearCart();
        }
    } else {
        clearCart();
    }
}

function saveCart() {
    localStorage.setItem("hyperlocal_cart", JSON.stringify(cart));
}

function clearCart() {
    cart = {
        shopId: currentShopId,
        items: {}
    };
    saveCart();
}

function addToCart(productId, name, price) {
    cart.shopId = currentShopId;
    cart.items[productId] = {
        name: name,
        price: parseFloat(price),
        quantity: 1
    };
    saveCart();
    renderCart();
}

function updateCartItem(productId, delta) {
    if (!cart.items[productId]) return;
    
    cart.items[productId].quantity += delta;
    
    if (cart.items[productId].quantity <= 0) {
        delete cart.items[productId];
    }
    
    saveCart();
    renderCart();
}

function renderCart() {
    const container = document.getElementById("cart-items-container");
    if (!container) return;
    
    container.innerHTML = "";
    
    const itemIds = Object.keys(cart.items);
    let totalItems = 0;
    let subtotal = 0.0;
    
    // Reset product catalog add buttons/quantity controls first
    document.querySelectorAll(".quantity-controls").forEach(ctrl => ctrl.style.display = "none");
    document.querySelectorAll(".btn-add").forEach(btn => btn.style.display = "block");
    
    if (itemIds.length === 0) {
        container.innerHTML = `
            <p style="color: var(--text-muted); text-align: center; padding: 2rem 0;" id="empty-cart-msg">
                Your cart is empty.<br>Add some delicious local products!
            </p>
        `;
        document.getElementById("cart-badge").innerText = "0 Items";
        document.getElementById("subtotal-val").innerText = "₹0.00";
        document.getElementById("delivery-fee-val").innerText = "₹0.00";
        document.getElementById("total-val").innerText = "₹0.00";
        return;
    }
    
    itemIds.forEach(id => {
        const item = cart.items[id];
        totalItems += item.quantity;
        const itemTotal = item.price * item.quantity;
        subtotal += itemTotal;
        
        // Update product card controls in the DOM if they exist
        const qtyCtrl = document.getElementById(`qty-ctrl-${id}`);
        const addBtn = document.getElementById(`btn-add-${id}`);
        const qtyVal = document.getElementById(`qty-val-${id}`);
        
        if (qtyCtrl && addBtn && qtyVal) {
            qtyCtrl.style.display = "flex";
            addBtn.style.display = "none";
            qtyVal.innerText = item.quantity;
        }
        
        // Append to sidebar list
        const itemDiv = document.createElement("div");
        itemDiv.className = "cart-item";
        itemDiv.innerHTML = `
            <div>
                <div class="cart-item-name">${item.name}</div>
                <div style="font-size: 0.75rem; color: var(--text-secondary)">${item.quantity} x ₹${item.price.toFixed(2)}</div>
            </div>
            <div style="display: flex; align-items: center; gap: 0.5rem;">
                <span class="cart-item-price">₹${itemTotal.toFixed(2)}</span>
                <button class="qty-btn" style="width:20px; height:20px; font-size:0.8rem;" onclick="updateCartItem(${id}, -1)">-</button>
                <button class="qty-btn" style="width:20px; height:20px; font-size:0.8rem;" onclick="updateCartItem(${id}, 1)">+</button>
            </div>
        `;
        container.appendChild(itemDiv);
    });
    
    // Flat delivery fee rules: free if subtotal is over ₹500, else flat ₹35
    const deliveryFee = subtotal > 500.0 ? 0.0 : 35.0;
    const grandTotal = subtotal + deliveryFee;
    
    document.getElementById("cart-badge").innerText = `${totalItems} ${totalItems === 1 ? 'Item' : 'Items'}`;
    document.getElementById("subtotal-val").innerText = `₹${subtotal.toFixed(2)}`;
    document.getElementById("delivery-fee-val").innerText = deliveryFee === 0.0 ? "FREE" : `₹${deliveryFee.toFixed(2)}`;
    document.getElementById("total-val").innerText = `₹${grandTotal.toFixed(2)}`;
}

function placeOrder(shopId) {
    const addressArea = document.getElementById("checkout-address");
    if (!addressArea || !addressArea.value.trim()) {
        alert("Please enter a valid delivery address.");
        return;
    }
    
    const itemIds = Object.keys(cart.items);
    if (itemIds.length === 0) {
        alert("Your cart is empty!");
        return;
    }
    
    const itemsData = itemIds.map(id => ({
        product_id: parseInt(id),
        quantity: cart.items[id].quantity
    }));
    
    const payload = {
        shop_id: shopId,
        items: itemsData,
        address: addressArea.value.trim()
    };
    
    fetch("/api/order/place", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify(payload)
    })
    .then(response => {
        if (response.status === 401) {
            window.location.href = "/login";
            throw new Error("Unauthorized");
        }
        return response.json();
    })
    .then(data => {
        if (data.success) {
            // Order placed successfully! Clear current cart.
            clearCart();
            window.location.href = `/track/${data.order_id}`;
        } else {
            alert("Order placement failed: " + data.message);
        }
    })
    .catch(err => {
        console.error("Checkout error:", err);
    });
}
