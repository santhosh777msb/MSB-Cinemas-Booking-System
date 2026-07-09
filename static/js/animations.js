// Handle Curtains opening on page load
document.addEventListener('DOMContentLoaded', () => {
    const curtains = document.getElementById('curtainsWrapper');
    if (curtains) {
        // Trigger curtain opening after a tiny delay to ensure smooth start
        setTimeout(() => {
            curtains.classList.add('open');
            // Hide curtains wrapper completely after transition is finished so it doesn't block interactions
            setTimeout(() => {
                curtains.classList.add('hidden');
            }, 1600);
        }, 300);
    }

    // Popcorn particles logic
    initPopcornParticles();
});

function initPopcornParticles() {
    const canvas = document.getElementById('popcornCanvas');
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    let particles = [];
    const maxParticles = 40;

    // Resize canvas
    function resizeCanvas() {
        canvas.width = canvas.parentElement.clientWidth;
        canvas.height = canvas.parentElement.clientHeight;
    }
    resizeCanvas();
    window.addEventListener('resize', resizeCanvas);

    class Popcorn {
        constructor() {
            this.reset();
            // Start at random heights initially
            this.y = Math.random() * canvas.height;
        }

        reset() {
            this.x = Math.random() * canvas.width;
            this.y = canvas.height + 20;
            this.radius = Math.random() * 6 + 4;
            this.speedY = -(Math.random() * 1.5 + 0.5);
            this.speedX = Math.random() * 0.6 - 0.3;
            // Fluffy popcorn color (cream/gold/white combination)
            this.color = Math.random() > 0.4 ? '#FFFDD0' : '#FFD700';
            this.rotation = Math.random() * 360;
            this.spin = Math.random() * 2 - 1;
        }

        update() {
            this.y += this.speedY;
            this.x += this.speedX;
            this.rotation += this.spin;

            // Reset when it goes off screen
            if (this.y < -20) {
                this.reset();
            }
        }

        draw() {
            ctx.save();
            ctx.translate(this.x, this.y);
            ctx.rotate((this.rotation * Math.PI) / 180);
            ctx.fillStyle = this.color;
            ctx.shadowColor = 'rgba(255, 215, 0, 0.3)';
            ctx.shadowBlur = 4;

            // Draw a fluffy popcorn cluster (3 overlapping circles)
            ctx.beginPath();
            ctx.arc(0, 0, this.radius * 0.7, 0, Math.PI * 2);
            ctx.arc(this.radius * 0.5, -this.radius * 0.2, this.radius * 0.6, 0, Math.PI * 2);
            ctx.arc(-this.radius * 0.4, -this.radius * 0.3, this.radius * 0.5, 0, Math.PI * 2);
            ctx.fill();
            ctx.restore();
        }
    }

    // Create particles
    for (let i = 0; i < maxParticles; i++) {
        particles.push(new Popcorn());
    }

    // Animation loop
    function animate() {
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        
        particles.forEach(p => {
            p.update();
            p.draw();
        });
        
        requestAnimationFrame(animate);
    }
    animate();
}
