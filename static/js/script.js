document.addEventListener('DOMContentLoaded', () => {
    /* --- Particle Canvas Animation --- */
    const canvas = document.getElementById('particle-canvas');
    if (canvas) {
        const ctx = canvas.getContext('2d');
        let width, height;
        let particles = [];
        const particleCount = 100;
        const connectionDistance = 150;

        function resize() {
            width = window.innerWidth;
            height = window.innerHeight;
            canvas.width = width;
            canvas.height = height;
        }

        class Particle {
            constructor() {
                this.x = Math.random() * width;
                this.y = Math.random() * height;
                this.vx = (Math.random() - 0.5) * 1.5;
                this.vy = (Math.random() - 0.5) * 1.5;
                this.size = Math.random() * 2 + 1;
                this.color = `rgba(79, 70, 229, ${Math.random() * 0.5 + 0.2})`; // Primary color variant
            }

            update() {
                this.x += this.vx;
                this.y += this.vy;

                if (this.x < 0) this.x = width;
                if (this.x > width) this.x = 0;
                if (this.y < 0) this.y = height;
                if (this.y > height) this.y = 0;
            }

            draw() {
                ctx.beginPath();
                ctx.arc(this.x, this.y, this.size, 0, Math.PI * 2);
                ctx.fillStyle = this.color;
                ctx.fill();
            }
        }

        function initParticles() {
            particles = [];
            for (let i = 0; i < particleCount; i++) {
                particles.push(new Particle());
            }
        }

        function animate() {
            ctx.clearRect(0, 0, width, height);

            particles.forEach(p => {
                p.update();
                p.draw();
            });

            // Draw connections
            particles.forEach((a, index) => {
                for (let j = index + 1; j < particles.length; j++) {
                    const b = particles[j];
                    const dx = a.x - b.x;
                    const dy = a.y - b.y;
                    const distance = Math.hypot(dx, dy);

                    if (distance < connectionDistance) {
                        ctx.beginPath();
                        ctx.moveTo(a.x, a.y);
                        ctx.lineTo(b.x, b.y);
                        // Opacity based on distance
                        const alpha = 1 - (distance / connectionDistance);
                        ctx.strokeStyle = `rgba(139, 92, 246, ${alpha * 0.4})`; // Accent color
                        ctx.lineWidth = 1;
                        ctx.stroke();
                    }
                }
            });

            requestAnimationFrame(animate);
        }

        window.addEventListener('resize', () => {
            resize();
            initParticles();
        });

        resize();
        initParticles();
        animate();
    }

    /* --- Form Interactions --- */
    const inputs = document.querySelectorAll('.form-control');
    inputs.forEach(input => {
        input.addEventListener('focus', () => {
            input.parentElement.classList.add('focused');
        });

        input.addEventListener('blur', () => {
            if (!input.value) {
                input.parentElement.classList.remove('focused');
            }
        });
    });

    /* --- Fade In --- */
    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('visible');
                observer.unobserve(entry.target);
            }
        });
    }, { threshold: 0.1 });

    document.querySelectorAll('.fade-in').forEach(el => {
        observer.observe(el);
    });
    /* --- Charts --- */
    const predictionDataEl = document.getElementById('prediction-data');
    if (predictionDataEl) {
        initCharts(predictionDataEl);
    }

    function initCharts(dataEl) {
        const prediction = parseFloat(dataEl.dataset.prediction);
        const studyHours = parseFloat(dataEl.dataset.study);
        const attendance = parseFloat(dataEl.dataset.attendance);
        const pastScores = parseFloat(dataEl.dataset.past);

        // Normalize data for radar chart (rough estimation for visual comparison)
        // Assumptions: Max Study Hours ~ 20, Max Attendance = 100, Max Score = 100
        const studyNorm = Math.min((studyHours / 20) * 100, 100);

        // Gauge Chart (Doughnut)
        const ctxGauge = document.getElementById('gaugeChart').getContext('2d');
        new Chart(ctxGauge, {
            type: 'doughnut',
            data: {
                labels: ['Score', 'Remaining'],
                datasets: [{
                    data: [prediction, 100 - prediction],
                    backgroundColor: [
                        'rgba(16, 185, 129, 0.8)', // Success Green
                        'rgba(229, 231, 235, 0.5)' // Light Gray
                    ],
                    borderWidth: 0,
                    hoverOffset: 4
                }]
            },
            options: {
                responsive: true,
                cutout: '70%',
                plugins: {
                    legend: { display: false },
                    tooltip: { enabled: false },
                    title: {
                        display: true,
                        text: 'Predicted Score',
                        font: { size: 16 }
                    }
                }
            },
            plugins: [{
                id: 'textCenter',
                beforeDraw: function (chart) {
                    var width = chart.width,
                        height = chart.height,
                        ctx = chart.ctx;

                    ctx.restore();
                    var fontSize = (height / 114).toFixed(2);
                    ctx.font = "bold " + fontSize + "em sans-serif";
                    ctx.textBaseline = "middle";
                    ctx.fillStyle = "#333";

                    var text = prediction.toFixed(1),
                        textX = Math.round((width - ctx.measureText(text).width) / 2),
                        textY = height / 2;

                    ctx.fillText(text, textX, textY);
                    ctx.save();
                }
            }]
        });

        // Radar Chart
        const ctxRadar = document.getElementById('radarChart').getContext('2d');
        new Chart(ctxRadar, {
            type: 'radar',
            data: {
                labels: ['Study Hours', 'Attendance', 'Past Performance'],
                datasets: [{
                    label: 'You',
                    data: [studyNorm, attendance, pastScores],
                    fill: true,
                    backgroundColor: 'rgba(79, 70, 229, 0.2)', // Primary brand color
                    borderColor: 'rgb(79, 70, 229)',
                    pointBackgroundColor: 'rgb(79, 70, 229)',
                    pointBorderColor: '#fff',
                    pointHoverBackgroundColor: '#fff',
                    pointHoverBorderColor: 'rgb(79, 70, 229)'
                }, {
                    label: 'Avg Successful Student',
                    data: [75, 90, 85], // Mock baseline
                    fill: true,
                    backgroundColor: 'rgba(209, 213, 219, 0.2)',
                    borderColor: 'rgb(209, 213, 219)',
                    pointBackgroundColor: 'rgb(209, 213, 219)',
                    pointBorderColor: '#fff',
                    pointHoverBackgroundColor: '#fff',
                    pointHoverBorderColor: 'rgb(209, 213, 219)'
                }]
            },
            options: {
                elements: {
                    line: { borderWidth: 3 }
                },
                scales: {
                    r: {
                        angleLines: { display: false },
                        suggestedMin: 0,
                        suggestedMax: 100
                    }
                }
            }
        });
    }
});
