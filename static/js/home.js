// ============================================
// Global Variables
// ============================================
let isDashboardHovered = false;
const particles = [];

// ============================================
// Initialize
// ============================================
document.addEventListener('DOMContentLoaded', function() {
    initializeScrollBehavior();
    initializeIntersectionObserver();
    initializeDashboardButton();
    initializeArrowAnimation();
});

// ============================================
// Smooth Scroll to Dashboard Section
// ============================================
function initializeScrollBehavior() {
    const scrollTriggers = document.querySelectorAll('[data-scroll-target]');

    if (!scrollTriggers.length) {
        return;
    }

    scrollTriggers.forEach(trigger => {
        trigger.addEventListener('click', function(e) {
            e.preventDefault();
            const targetId = trigger.getAttribute('data-scroll-target');
            const targetElement = document.getElementById(targetId);
            if (targetElement) {
                smoothScrollToElement(targetElement, 1400);
            }
        });
    });
}

// Custom smooth scroll function with specific duration
function smoothScrollToElement(element, duration = 1400) {
    const targetPosition = element.getBoundingClientRect().top + window.scrollY;
    const startPosition = window.scrollY;
    const distance = targetPosition - startPosition;
    const startTime = performance.now();

    function easeInOutQuad(t) {
        return t < 0.5 ? 2 * t * t : -1 + (4 - 2 * t) * t;
    }

    function scroll(currentTime) {
        const elapsed = currentTime - startTime;
        const progress = Math.min(elapsed / duration, 1);
        const ease = easeInOutQuad(progress);

        window.scrollTo(0, startPosition + distance * ease);

        if (progress < 1) {
            requestAnimationFrame(scroll);
        }
    }

    requestAnimationFrame(scroll);
}

// ============================================
// Intersection Observer for Animations
// ============================================
function initializeIntersectionObserver() {
    const options = {
        threshold: 0.1,
        rootMargin: '-100px 0px'
    };

    const observer = new IntersectionObserver(function(entries) {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                if (entry.target.classList.contains('fade-in-up')) {
                    entry.target.classList.add('visible');
                }
                observer.unobserve(entry.target);
            }
        });
    }, options);

    // Observe all fade-in-up elements
    document.querySelectorAll('.fade-in-up').forEach(element => {
        observer.observe(element);
    });
}

// ============================================
// Dashboard Button with Particle Effects
// ============================================
function initializeDashboardButton() {
    const dashboardBtn = document.getElementById('dashboardBtn');
    const particlesContainer = document.querySelector('.particles-container');

    if (dashboardBtn) {
        dashboardBtn.addEventListener('click', function() {
            window.location.href = '/dashboard';
        });

        dashboardBtn.addEventListener('mouseenter', function() {
            isDashboardHovered = true;
            createParticleFountain(particlesContainer);
        });

        dashboardBtn.addEventListener('mouseleave', function() {
            isDashboardHovered = false;
        });
    }
}

// ============================================
// Particle Fountain Animation
// ============================================
function createParticleFountain(container) {
    const sides = ['top', 'bottom', 'left', 'right'];
    const dashboardBtn = document.getElementById('dashboardBtn');
    const btnRect = dashboardBtn.getBoundingClientRect();
    const btnCenterX = window.scrollX + btnRect.left + btnRect.width / 2;
    const btnCenterY = window.scrollY + btnRect.top + btnRect.height / 2;

    // Create 8 particles from each side (32 total)
    sides.forEach(side => {
        for (let i = 0; i < 8; i++) {
            setTimeout(() => {
                if (isDashboardHovered) {
                    createParticle(container, btnCenterX, btnCenterY, side);
                }
            }, i * 50);
        }
    });
}

function createParticle(container, startX, startY, side) {
    const particle = document.createElement('div');
    particle.className = 'particle';
    container.appendChild(particle);

    let initialX = 0;
    let initialY = 0;
    let endX = 0;
    let endY = 1000;
    let duration = 3000 + Math.random() * 1500;

    // Determine particle trajectory based on side
    if (side === 'left') {
        initialX = -60;
        endX = -120;
    } else if (side === 'right') {
        initialX = 60;
        endX = 120;
    } else if (side === 'top') {
        initialY = -30;
        endX = (Math.random() - 0.5) * 100;
    } else if (side === 'bottom') {
        initialY = 30;
        endX = (Math.random() - 0.5) * 100;
    }

    // Set initial position
    particle.style.left = startX + 'px';
    particle.style.top = startY + 'px';
    particle.style.transform = `translate(${initialX}px, ${initialY}px)`;

    // Animate particle falling
    const startTime = performance.now();

    function animate(currentTime) {
        const elapsed = currentTime - startTime;
        const progress = Math.min(elapsed / duration, 1);

        // Easing function (ease-in)
        const easeProgress = progress * progress;

        const currentX = initialX + (endX - initialX) * easeProgress;
        const currentY = initialY + (endY - initialY) * easeProgress;
        const rotation = progress * 360;
        const scale = 1 - progress;
        const opacity = 1 - easeProgress;

        particle.style.transform = `translate(calc(-50% + ${currentX}px), calc(-50% + ${currentY}px)) rotate(${rotation}deg) scale(${scale})`;
        particle.style.opacity = opacity;

        if (progress < 1) {
            requestAnimationFrame(animate);
        } else {
            particle.remove();
        }
    }

    requestAnimationFrame(animate);
}

// ============================================
// Arrow Icon Animation
// ============================================
function initializeArrowAnimation() {
    const btnIcon = document.querySelector('.btn-icon');
    if (btnIcon) {
        btnIcon.style.animation = 'slideInOut 1.5s infinite';
    }
}

// ============================================
// Lazy Load Images
// ============================================
function lazyLoadImages() {
    const images = document.querySelectorAll('img[data-src]');
    
    const imageObserver = new IntersectionObserver((entries, observer) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                const img = entry.target;
                img.src = img.dataset.src;
                img.removeAttribute('data-src');
                observer.unobserve(img);
            }
        });
    });

    images.forEach(img => imageObserver.observe(img));
}

// ============================================
// Smooth Anchor Links
// ============================================
function initializeSmoothAnchors() {
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });
}

// Call smooth anchors initialization if needed
initializeSmoothAnchors();

// ============================================
// Viewport Height Fix (Mobile)
// ============================================
function setViewportHeight() {
    const vh = window.innerHeight * 0.01;
    document.documentElement.style.setProperty('--vh', `${vh}px`);
}

window.addEventListener('resize', setViewportHeight);
setViewportHeight();

// ============================================
// Add Console Message
// ============================================
console.log('%c🎉 InvoScanAI - Pure HTML/CSS/JS Version', 'color: #00D9FF; font-size: 16px; font-weight: bold;');
console.log('%cReady to scroll and explore!', 'color: #00D9FF; font-size: 12px;');
