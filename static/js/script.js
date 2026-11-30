function filterItems() {
    const search = document.getElementById("searchInput").value.toLowerCase().trim();
    const college = document.getElementById("collegeFilter").value.toLowerCase();
    const city = document.getElementById("cityFilter").value.toLowerCase();
    const status = document.getElementById("statusFilter").value.toLowerCase();

    const cards = document.querySelectorAll(".item-card");

    cards.forEach(card => {
        const matchesSearch = card.innerText.toLowerCase().includes(search);
        const matchesCollege = !college || card.dataset.college === college;
        const matchesCity = !city || card.dataset.city === city;
        const matchesStatus = !status || card.dataset.status === status;

        card.style.display =
            matchesSearch && matchesCollege &&
            matchesCity && matchesStatus ? "" : "none";
    });
}

function resetFilters() {
    document.getElementById("searchInput").value = "";
    document.getElementById("collegeFilter").value = "";
    document.getElementById("cityFilter").value = "";
    document.getElementById("statusFilter").value = "";

    filterItems();
}