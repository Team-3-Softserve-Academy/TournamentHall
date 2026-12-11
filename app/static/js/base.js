document.addEventListener('DOMContentLoaded', () => {
    // Flash messages: close button, success messages hide on their own.
    document.querySelectorAll('.alert-closable').forEach((alert) => {
        alert.querySelector('.btn-close').addEventListener('click', () => alert.remove());
        if (alert.dataset.category !== 'error') {
            setTimeout(() => alert.remove(), 5000);
        }
    });

    // File inputs with data-max-bytes: block too-large files before upload.
    document.querySelectorAll('input[type="file"][data-max-bytes]').forEach((input) => {
        const maxBytes = Number(input.dataset.maxBytes);
        const maxMb = (maxBytes / 1048576).toFixed(0);
        const feedback = document.createElement('div');
        feedback.className = 'invalid-feedback';
        input.after(feedback);

        input.addEventListener('change', () => {
            const file = input.files[0];
            const tooLarge = Boolean(file) && file.size > maxBytes;
            const message = tooLarge
                ? `Photo is too large: ${(file.size / 1048576).toFixed(1)} MB (max ${maxMb} MB).`
                : '';
            input.setCustomValidity(message);
            input.classList.toggle('is-invalid', tooLarge);
            feedback.textContent = message;
        });
    });
});