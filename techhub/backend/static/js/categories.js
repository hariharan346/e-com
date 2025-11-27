document.addEventListener('DOMContentLoaded', function () {
    // Load initial cart count
    if (typeof loadCartFromServer === 'function') {
        loadCartFromServer();
    }

    // Add hover effects to category cards
    const categoryCards = document.querySelectorAll('.category-card');
    categoryCards.forEach(card => {
        card.addEventListener('mouseenter', function () {
            this.style.transform = 'translateY(-8px) scale(1.02)';
        });

        card.addEventListener('mouseleave', function () {
            this.style.transform = 'translateY(0) scale(1)';
        });
    });

    // Add click animation
    categoryCards.forEach(card => {
        card.addEventListener('click', function (e) {
            // Add click animation
            this.style.transform = 'scale(0.98)';
            setTimeout(() => {
                this.style.transform = 'translateY(-8px) scale(1.02)';
            }, 100);
        });
    });
});

console.log('TechHub Categories loaded successfully! 📂');