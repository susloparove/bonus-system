const API = "http://192.168.0.129:8000";

let token = null;

function setAuthHeader() {
  return {
    "Content-Type": "application/json",
    "Authorization": "Bearer " + token
  };
}

// ---------- LOGIN ----------
async function login() {
  const phone = document.getElementById("phone").value;
  const password = document.getElementById("password").value;

  const res = await fetch(`${API}/auth/login`, {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({phone, password})
  });

  const data = await res.json();

  if (data.access_token) {
    token = data.access_token;
    document.getElementById("tokenStatus").innerText = "Logged in";
  } else {
    alert("Login failed");
  }
}

// ---------- BALANCE ----------
async function getBalance() {
  const phone = document.getElementById("clientPhone").value;

  const res = await fetch(`${API}/bonus/${phone}`, {
    headers: setAuthHeader()
  });

  const data = await res.json();
  document.getElementById("balance").innerText = data.balance;
}

// ---------- HISTORY ----------
async function getHistory() {
  const phone = document.getElementById("clientPhone").value;

  const res = await fetch(`${API}/bonus/history/${phone}`, {
    headers: setAuthHeader()
  });

  const data = await res.json();

  let html = "<table><tr><th>Type</th><th>Amount</th><th>Bonus</th><th>Date</th></tr>";

  data.forEach(t => {
    html += `<tr>
      <td>${t.type}</td>
      <td>${t.amount}</td>
      <td>${t.bonus}</td>
      <td>${t.date}</td>
    </tr>`;
  });

  html += "</table>";

  document.getElementById("history").innerHTML = html;
}

// ---------- ACCRUAL ----------
async function accrual() {
  const phone = document.getElementById("phoneOp").value;
  const amount = document.getElementById("amount").value;
  const bonus_amount = document.getElementById("bonusAmount").value;

  await fetch(`${API}/bonus/accrual`, {
    method: "POST",
    headers: setAuthHeader(),
    body: JSON.stringify({phone, amount, bonus_amount})
  });

  alert("Accrual done");
}

// ---------- WRITEOFF ----------
async function writeoff() {
  const phone = document.getElementById("phoneOp").value;
  const amount = document.getElementById("amount").value;
  const bonus_amount = document.getElementById("bonusAmount").value;

  await fetch(`${API}/bonus/writeoff`, {
    method: "POST",
    headers: setAuthHeader(),
    body: JSON.stringify({phone, amount, bonus_amount})
  });

  alert("Writeoff done");
}