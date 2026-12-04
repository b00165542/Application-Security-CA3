(function () {
    var radios = document.querySelectorAll('input[name="order_type"]');
    var box = document.getElementById('delivery-fields');
    var address = document.getElementById('delivery_address');
    function update() {
        var checked = document.querySelector('input[name="order_type"]:checked');
        var isDelivery = checked && checked.value === 'delivery';
        box.hidden = !isDelivery;
        address.required = isDelivery;
    }
    radios.forEach(function (radio) { radio.addEventListener('change', update); });
    update();
})();
