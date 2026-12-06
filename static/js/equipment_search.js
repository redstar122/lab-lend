// LabLend - live equipment search using the Fetch API.
//
// How it works:
// 1. The custodian types in the search box.
// 2. We request the JSON endpoint (/api/equipment/) with fetch().
// 3. We keep only the items whose name contains the search text.
// 4. We rebuild the table rows, without reloading the page.

document.addEventListener('DOMContentLoaded', function () {
    const searchInput = document.getElementById('equipment-search');
    const tableBody = document.getElementById('equipment-table-body');
    const searchStatus = document.getElementById('search-status');

    if (!searchInput || !tableBody) {
        return; // not on the equipment page
    }

    const apiUrl = searchInput.dataset.apiUrl;
    let typingTimer = null;

    // Same badge colors as Equipment.status_badge_class() in models.py
    const badgeClasses = {
        'Available': 'text-bg-success',
        'Borrowed': 'text-bg-warning',
        'Under Repair': 'text-bg-secondary',
    };

    // Prevent HTML injection when we insert text into the table.
    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    function buildRow(item) {
        const badgeClass = badgeClasses[item.status] || 'text-bg-light';
        // These URLs match the patterns in equipment/urls.py
        const editUrl = '/equipment/' + item.id + '/edit/';
        const deleteUrl = '/equipment/' + item.id + '/delete/';

        return `
            <tr id="equipment-row-${item.id}">
                <td class="fw-semibold">${escapeHtml(item.name)}</td>
                <td>${escapeHtml(item.category)}</td>
                <td><code>${escapeHtml(item.serial_number)}</code></td>
                <td><span class="badge ${badgeClass}">${escapeHtml(item.status)}</span></td>
                <td class="text-end text-nowrap">
                    <a href="${editUrl}" class="btn btn-sm btn-outline-primary edit-button" id="edit-equipment-${item.id}">
                        <i class="bi bi-pencil"></i> Edit
                    </a>
                    <a href="${deleteUrl}" class="btn btn-sm btn-outline-danger delete-button" id="delete-equipment-${item.id}">
                        <i class="bi bi-trash"></i> Delete
                    </a>
                </td>
            </tr>`;
    }

    function showRows(items, searchTerm, totalCount) {
        if (items.length === 0) {
            const message = searchTerm ? 'No equipment matches your search.' : 'No equipment registered yet.';
            tableBody.innerHTML = `<tr><td colspan="5" class="text-center text-muted py-4">${message}</td></tr>`;
        } else {
            tableBody.innerHTML = items.map(buildRow).join('');
        }

        if (searchTerm) {
            searchStatus.textContent = `Showing ${items.length} of ${totalCount} items`;
        } else {
            searchStatus.textContent = `${totalCount} item${totalCount === 1 ? '' : 's'}`;
        }
    }

    async function searchEquipment() {
        const searchTerm = searchInput.value.trim().toLowerCase();

        try {
            const response = await fetch(apiUrl, { headers: { 'Accept': 'application/json' } });

            if (response.status === 401) {
                // Session expired: go back to the login page.
                window.location.href = '/login/?next=/equipment/';
                return;
            }
            if (!response.ok) {
                throw new Error('Server responded with status ' + response.status);
            }

            const data = await response.json();
            const matches = data.equipment.filter(function (item) {
                return item.name.toLowerCase().includes(searchTerm);
            });

            showRows(matches, searchTerm, data.equipment.length);
        } catch (error) {
            console.error(error);
            searchStatus.textContent = 'Could not load search results. Please try again.';
        }
    }

    // Wait until the user pauses typing (300 ms) before sending a request.
    searchInput.addEventListener('input', function () {
        clearTimeout(typingTimer);
        typingTimer = setTimeout(searchEquipment, 300);
    });
});
