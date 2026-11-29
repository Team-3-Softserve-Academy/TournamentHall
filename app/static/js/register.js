document.addEventListener('DOMContentLoaded', () => {
    const roleRadios = document.querySelectorAll(
        'input[name="role"]'
    );

    const attributes = document.getElementById('attributes-section');
    const profile = document.getElementById('profile-section');

    const houseSelect = document.getElementById('house_id');
    const newHouseFields = document.getElementById('new-house-fields');
    const lordOnlyOption = houseSelect.querySelector('[data-lord-only]');
    const emptyOption = houseSelect.querySelector('[data-empty-option]');

    function updateHouseFields() {
        const role = document.querySelector('input[name="role"]:checked')?.value;
        const isLord = role === 'Lord';

        lordOnlyOption.hidden = !isLord;
        emptyOption.textContent = isLord ? 'Choose your house' : 'No house';
        if (!isLord && houseSelect.value === 'new') houseSelect.value = '';

        newHouseFields.style.display = (isLord && houseSelect.value === 'new') ? 'block' : 'none';
    }

    houseSelect.addEventListener('change', updateHouseFields);

    function updateRoleSections() {
        const selectedRole = document.querySelector(
            'input[name="role"]:checked'
        );

        if (!selectedRole) return;

        if (selectedRole.value === 'Knight') {
            attributes.style.display = 'block';
            profile.style.display = 'block';
        } else if (selectedRole.value === 'Lord') {
            attributes.style.display = 'none';
            profile.style.display = 'block';
        } else {
            attributes.style.display = 'none';
            profile.style.display = 'none';
        }

        updateHouseFields();
    }

    roleRadios.forEach(radio => {
        radio.addEventListener('change', updateRoleSections);
    });

    updateRoleSections();
});
