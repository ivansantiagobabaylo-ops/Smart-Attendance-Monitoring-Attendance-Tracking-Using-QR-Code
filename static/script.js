let currentRole = null;

function selectRole(role) {
    currentRole = role;
    const roleSelection = document.getElementById('roleSelection');
    const loginForm = document.getElementById('loginForm');
    const roleIcon = document.getElementById('roleIcon');
    const roleTitle = document.getElementById('roleTitle');
    const roleSubtitle = document.getElementById('roleSubtitle');

    roleSelection.classList.remove('slide-enter');
    roleSelection.classList.add('slide-exit');

    setTimeout(() => {
        roleSelection.style.display = 'none';
        loginForm.style.display = 'block';
        
        loginForm.classList.remove('slide-exit');
        loginForm.classList.add('slide-enter');

        if (role === 'student') {
            roleIcon.className = 'inline-flex items-center justify-center w-16 h-16 rounded-full mb-3 text-white text-2xl shadow-lg student-theme';
            roleIcon.innerHTML = '<i class="fas fa-graduation-cap"></i>';
            roleTitle.textContent = 'Student Login';
            roleSubtitle.textContent = 'View your attendance & scan QR codes';
        } else {
            roleIcon.className = 'inline-flex items-center justify-center w-16 h-16 rounded-full mb-3 text-white text-2xl shadow-lg teacher-theme';
            roleIcon.innerHTML = '<i class="fas fa-chalkboard-user"></i>';
            roleTitle.textContent = 'Teacher Login';
            roleSubtitle.textContent = 'Manage attendance & generate QR codes';
        }
    }, 400);
}

function goBack() {
    const roleSelection = document.getElementById('roleSelection');
    const loginForm = document.getElementById('loginForm');

    loginForm.classList.remove('slide-enter');
    loginForm.classList.add('slide-exit');

    setTimeout(() => {
        loginForm.style.display = 'none';
        roleSelection.style.display = 'block';
        roleSelection.classList.remove('slide-exit');
        roleSelection.classList.add('slide-enter');
        currentRole = null;
    }, 400);
}

function togglePassword() {
    const passwordInput = document.getElementById('password');
    const eyeIcon = document.getElementById('eyeIcon');
    
    if (passwordInput.type === 'password') {
        passwordInput.type = 'text';
        eyeIcon.classList.replace('fa-eye', 'fa-eye-slash');
    } else {
        passwordInput.type = 'password';
        eyeIcon.classList.replace('fa-eye-slash', 'fa-eye');
    }
}

async function handleLogin(e) {
    e.preventDefault();
    const email = document.getElementById('email').value;
    const password = document.getElementById('password').value;
    const btn = e.target.querySelector('button[type="submit"]');
    const originalText = btn.innerHTML;
    
    btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Authenticating...';
    btn.disabled = true;
    
    try {
        const response = await fetch('/login', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ email, password })
        });

        const result = await response.json();

        if (response.ok) {
            btn.innerHTML = '<i class="fas fa-check"></i> Success!';
            btn.style.background = '#10b981';
            
            setTimeout(() => {
                if (result.role === 'student') {
                    window.location.href = "/student_dashboard";
                } else if (result.role === 'teacher') {
                    window.location.href = "/teacher_dashboard";
                } else if (result.role === 'admin') {
                    window.location.href = "/secret_admin_portal_99";
                }
            }, 800);
        } else {
            throw new Error(result.message || "Invalid Login");
        }
    } catch (error) {
        btn.innerHTML = '<i class="fas fa-times"></i> Failed';
        btn.style.background = '#ef4444';
        alert(error.message);
        
        setTimeout(() => {
            btn.innerHTML = originalText;
            btn.disabled = false;
            btn.style.background = '';
        }, 1500);
    }
}

// --- Save Profile details to MySQL ---
async function handleProfileUpdate(e) {
    e.preventDefault();
    const form = e.target;
    const formData = new FormData(form);
    const btn = form.querySelector('button[type="submit"]');
    const originalText = btn.innerHTML;

    btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Saving...';
    btn.disabled = true;

    try {
        const response = await fetch('/update_profile', {
            method: 'POST',
            body: formData 
        });

        if (response.ok) {
            btn.innerHTML = '<i class="fas fa-check"></i> Profile Saved!';
            btn.style.background = '#10b981';
            
            setTimeout(() => {
                btn.innerHTML = originalText;
                btn.disabled = false;
                btn.style.background = '';
                window.location.reload(); 
            }, 1500);
        } else {
            throw new Error("Failed to save profile");
        }
    } catch (error) {
        btn.innerHTML = '<i class="fas fa-times"></i> Error';
        btn.style.background = '#ef4444';
        alert(error.message);
        
        setTimeout(() => {
            btn.innerHTML = originalText;
            btn.disabled = false;
            btn.style.background = '';
        }, 1500);
    }
}

// --- NEW FUNCTION: Handle Attendance via QR Scan ---
async function handleQRScan(decodedText) {
    // This is called when the student scans the Teacher's QR code
    try {
        const response = await fetch('/scan_attendance', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        });

        const result = await response.json();

        if (response.ok) {
            alert("✅ Attendance Recorded: " + result.message);
            // Redirect to dashboard to see the new record
            window.location.href = "/student_dashboard";
        } else {
            alert("❌ Error: " + result.message);
        }
    } catch (error) {
        console.error("Scan Error:", error);
        alert("Failed to record attendance. Check connection.");
    }
}

document.addEventListener('DOMContentLoaded', () => {
    const shapes = document.querySelectorAll('.floating-shape');
    shapes.forEach((shape, index) => {
        shape.style.animationDelay = `${index * 5}s`;
    });

    const profileForm = document.getElementById('profileForm');
    if (profileForm) {
        profileForm.addEventListener('submit', handleProfileUpdate);
    }
    
    // Example: If using a login form on the index page
    const loginFormElement = document.getElementById('loginFormElement');
    if (loginFormElement) {
        loginFormElement.addEventListener('submit', handleLogin);
    }
});