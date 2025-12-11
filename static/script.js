const tableBody = document.getElementById('tendersTable');
const modal = new bootstrap.Modal(document.getElementById('tenderModal'));
const detailsContainer = document.getElementById('tenderDetails');
let currentTenderId = null;

async function loadTenders() {
    tableBody.innerHTML = '<tr><td colspan="6" class="text-center text-muted">Загрузка...</td></tr>';
    try {
        const res = await axios.get('/api/tenders');
        const tenders = res.data;

        if (!tenders || tenders.length === 0) {
            tableBody.innerHTML = '<tr><td colspan="6" class="text-center text-muted">Нет данных</td></tr>';
            return;
        }

        tableBody.innerHTML = '';
        tenders.forEach(t => {
            const row = `
                <tr>
                    <td>${t.id}</td>
                    <td>${t.name}</td>
                    <td>${t.customer}</td>
                    <td>${t.price || '—'}</td>
                    <td>${t.date || '—'}</td>
                    <td>
                        <button class="btn btn-sm btn-outline-primary" onclick="showDetails(${t.id})">
                            Подробнее
                        </button>
                    </td>
                </tr>
            `;
            tableBody.insertAdjacentHTML('beforeend', row);
        });
    } catch (err) {
        console.error('Ошибка при загрузке реестра:', err);
        tableBody.innerHTML = '<tr><td colspan="6" class="text-danger text-center">Ошибка загрузки данных</td></tr>';
    }
}

async function showDetails(id) {
    currentTenderId = id;
    detailsContainer.innerHTML = 'Загрузка...';
    modal.show();

    try {
        const res = await axios.get(`/api/tender/${id}`);
        const data = res.data;
        const docsHtml = data.documents && data.documents.length > 0
            ? data.documents.map(d => `<li><a href="${d.url}" target="_blank">${d.name}</a></li>`).join('')
            : '<li class="text-muted">Нет документов</li>';

        detailsContainer.innerHTML = `
            <h5>${data.name}</h5>
            <p><strong>Заказчик:</strong> ${data.customer}</p>
            <p><strong>Описание:</strong> ${data.description}</p>
            <p><strong>Сумма:</strong> ${data.price || '—'}</p>
            <p><strong>Дата публикации:</strong> ${data.date || '—'}</p>
            <hr>
            <h6>Документы:</h6>
            <ul>${docsHtml}</ul>
        `;
    } catch (err) {
        detailsContainer.innerHTML = '<p class="text-danger">Ошибка при загрузке деталей закупки.</p>';
    }
}

document.getElementById('btnDownloadZip').addEventListener('click', async () => {
    if (!currentTenderId) return;
    try {
        const response = await axios.get(`/api/download/${currentTenderId}`, { responseType: 'blob' });
        const url = window.URL.createObjectURL(new Blob([response.data]));
        const a = document.createElement('a');
        a.href = url;
        a.download = `tender_${currentTenderId}.zip`;
        document.body.appendChild(a);
        a.click();
        a.remove();
    } catch (err) {
        alert('Ошибка при скачивании ZIP.');
    }
});

document.getElementById('btnExport').addEventListener('click', async () => {
    try {
        const response = await axios.get('/api/export', { responseType: 'blob' });
        const url = window.URL.createObjectURL(new Blob([response.data]));
        const a = document.createElement('a');
        a.href = url;
        a.download = 'tenders.xlsx';
        document.body.appendChild(a);
        a.click();
        a.remove();
    } catch (err) {
        alert('Ошибка при экспорте данных.');
    }
});

document.getElementById('btnRefresh').addEventListener('click', async () => {
    try {
        await axios.get('/api/update');
        await loadTenders();
    } catch (err) {
        alert('Ошибка при обновлении реестра.');
    }
});

loadTenders();
