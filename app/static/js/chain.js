// Blockchain actions signed by the logged-in user in MetaMask (ethers.js v6).
// Flow: ask Flask what to send -> MetaMask signs -> save tx hash in Flask -> wait -> refresh.
const CFG = window.APP_CHAIN;
const csrf = document.querySelector('meta[name="csrf-token"]').content;

function showAlert(message, type = "danger") {
  document.getElementById("chain-alert").innerHTML =
    `<div class="alert alert-${type}">${message}</div>`;
}

async function getContract() {
  if (!window.ethereum) throw new Error("MetaMask is not installed in this browser.");
  if (!CFG.address) throw new Error("CONTRACT_ADDRESS is not set in the .env file.");
  let provider = new ethers.BrowserProvider(window.ethereum);
  await provider.send("eth_requestAccounts", []);
  const network = await provider.getNetwork();
  if (Number(network.chainId) !== CFG.chainId) {
    await window.ethereum.request({
      method: "wallet_switchEthereumChain",
      params: [{ chainId: "0x" + CFG.chainId.toString(16) }],
    });
    provider = new ethers.BrowserProvider(window.ethereum);   // reconnect after switching
  }
  const abi = await (await fetch(CFG.abiUrl)).json();
  return new ethers.Contract(CFG.address, abi, await provider.getSigner());
}

function readableError(err) {
  if (err.code === "ACTION_REJECTED") return "You cancelled the transaction in MetaMask.";
  const reason = err.reason || err.shortMessage || err.message || String(err);
  if (reason.includes("Not authorised")) return "Your wallet is not authorised in the smart contract. Ask the administrator.";
  if (reason.includes("Only admin")) return "Only the contract administrator's wallet can do this.";
  return "Blockchain error: " + reason;
}

async function pollStatus(kind, id) {
  for (let i = 0; i < 60; i++) {                       // up to about 3 minutes
    const res = await (await fetch(`/api/${kind}/${id}/tx-status`)).json();
    if (res.status === "confirmed" || res.status === "failed") return res.status;
    await new Promise(r => setTimeout(r, 3000));
  }
  return "pending";
}

async function sendChainAction(button) {
  const { kind, id, action } = button.dataset;
  button.disabled = true;
  const oldText = button.textContent;
  button.textContent = "Waiting for MetaMask...";
  try {
    const query = action ? `?action=${action}` : "";
    const dataRes = await fetch(`/api/${kind}/${id}/chain-data${query}`);
    const data = await dataRes.json();
    if (!dataRes.ok) throw new Error(data.error || "Could not prepare the transaction.");

    const contract = await getContract();
    const tx = await contract[data.method](...data.args);      // MetaMask opens here

    await fetch(`/api/${kind}/${id}/tx`, {                      // status becomes "pending"
      method: "POST",
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrf },
      body: JSON.stringify({ tx_hash: tx.hash, action: data.action }),
    });
    button.textContent = "Pending confirmation...";
    showAlert(`Transaction sent. <a href="${CFG.explorer}/tx/${tx.hash}" target="_blank" rel="noopener">View on Etherscan</a>. Waiting for confirmation...`, "warning");
    const status = await pollStatus(kind, id);
    showAlert(status === "confirmed" ? "Transaction confirmed on the blockchain." : `Transaction ${status}.`,
              status === "confirmed" ? "success" : "danger");
    setTimeout(() => location.reload(), 1200);
  } catch (err) {
    showAlert(readableError(err));
    button.disabled = false;
    button.textContent = oldText;
  }
}

document.querySelectorAll(".js-chain").forEach(b => b.addEventListener("click", () => sendChainAction(b)));

// Records that are still pending when the page loads: keep checking and refresh when done.
document.querySelectorAll(".js-poll").forEach(async el => {
  const status = await pollStatus(el.dataset.kind, el.dataset.id);
  if (status !== "pending") location.reload();
});

const walletBtn = document.getElementById("wallet-btn");
if (walletBtn) walletBtn.addEventListener("click", async () => {
  try {
    const contract = await getContract();
    const addr = await contract.runner.getAddress();
    walletBtn.textContent = addr.slice(0, 6) + "..." + addr.slice(-4);
  } catch (err) { showAlert(readableError(err)); }
});
