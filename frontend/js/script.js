function togglePasswordDisplay(field, self) {
    event.preventDefault(); // Prevents page refresh on click
    
    let fieldObj = document.getElementById(field);
    let selfObj = document.getElementById(self);
    
    fieldObj.type = fieldObj.type === 'password' ? 'text' : 'password';
    selfObj.textContent = fieldObj.type === 'password' ? 'Show' : 'Hide';
}

function closePopup() {
    document.getElementById("popup-overlay").style.display = 'none';
    document.getElementById("popup-login").style.display = 'none';
    document.getElementById("popup-signup").style.display = 'none';
}

function openSignup() {
    document.getElementById("popup-overlay").style.display = 'flex';
    
    document.getElementById("popup-login").style.display = 'none';
    document.getElementById("popup-signup").style.display = 'inline';
    
    console.log(overlay.style.display);
}

function openLogin() {
    document.getElementById("popup-overlay").style.display = 'flex';
    
    document.getElementById("popup-login").style.display = 'inline';
    document.getElementById("popup-signup").style.display = 'none';
    
    console.log('login opened');
}

function signup() {
    // Check if passwords match
    // if () {
    //     document.getElementById("pw-warning").style.display = 'inline';
    //     return
    // }

    document.getElementById("pw-warning").style.display = 'none';

    // add code here...
}