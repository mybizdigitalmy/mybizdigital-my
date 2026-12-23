(() => {
  const sheet = document.querySelector('#estimate');
  const rows = [...sheet.querySelectorAll('.line')];
  const format = decimals => new Intl.NumberFormat('en-MY', {
    minimumFractionDigits: decimals, maximumFractionDigits: decimals
  });
  const whole = format(0), money = format(2);
  const read = input => /^\d{1,6}$/.test(input.value) ? Number(input.value) : null;
  function update(){
    let sales = 0, invalid = false;
    for(const row of rows){
      const input = row.querySelector('input');
      const quantity = read(input);
      input.setAttribute('aria-invalid',String(quantity === null));
      const amount = quantity * Number(row.dataset.price);
      row.querySelector('.subtotal').textContent = quantity === null ? '—' : 'RM'+whole.format(amount/10);
      row.querySelector('[data-step="-1"]').disabled = !quantity;
      row.querySelector('[data-step="1"]').disabled = quantity === 999999;
      invalid ||= quantity === null;
      sales += amount;
    }
    sheet.querySelector('#calc-error').textContent = invalid ? 'Enter a whole quantity from 0 to 999,999 without commas.' : '';
    sheet.querySelector('output').classList.toggle('long',sales >= 100000);
    sheet.querySelector('output').textContent = invalid ? '—' : 'RM'+money.format(sales/10);
    sheet.querySelector('#basis').textContent = invalid ? 'Check the quantities to see your estimate.' : '10% of RM'+whole.format(sales)+' in eligible sales';
  }
  sheet.addEventListener('input',update);
  sheet.addEventListener('click',event=>{
    const button = event.target.closest('button');
    if(!button)return;
    if(button.id==='reset'){
      rows.forEach(row=>row.querySelector('input').value='0');
    }else{
      const input = button.parentElement.querySelector('input');
      input.value = String(Math.max(0,Math.min(999999,(read(input)??0)+Number(button.dataset.step))));
    }
    update();
  });
  update();
})();
