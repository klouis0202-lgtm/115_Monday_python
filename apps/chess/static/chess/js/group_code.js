const copyGroupCode = document.querySelector("[data-copy-group-code]");
copyGroupCode?.addEventListener("click", async () => {
  const code = document.getElementById("group-code");
  const status = document.querySelector("[data-copy-status]");
  try {
    await navigator.clipboard.writeText(code.value);
    status.textContent = "已複製群組代碼";
  } catch {
    code.focus();
    code.select();
    status.textContent = "請手動複製已選取的代碼";
  }
});
