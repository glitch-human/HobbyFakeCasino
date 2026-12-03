const $ = id => document.getElementById(id);

// Get CSRF token from cookies for Django POST requests
function getCookie(name) {
  const m = document.cookie.match('(^|;)\\s*' + name + '\\s*=\\s*([^;]+)');
  return m ? m.pop() : '';
}

$('spin-btn').onclick = async () => {
  const bet = parseInt($('bet').value, 10);
  if (!bet || bet <= 0) return alert('invalid bet');

  const currentBalance = parseInt($('balance').textContent, 10);
  if (bet > currentBalance) {
    alert('You do not have enough balance for that bet!');
    return;
  }

  $('spin-btn').disabled = true;
  $('message').textContent = '';
  $('message').className = 'message';

  let data;
  try {
    const res = await fetch('/api/spin/', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-CSRFToken': getCookie('csrftoken'),
      },
      body: JSON.stringify({ bet: bet }),
    });
    data = await res.json();
    if (data.error) throw new Error(data.error);
  } catch (err) {
    alert(err.message);
    $('spin-btn').disabled = false;
    return;
  }

  await animateReels(data.result);

  $('balance').textContent = data.balance;
  addHistoryRow(data.result, bet, data.win);

  const msg = $('message');
  if (data.win > 0) {
    msg.textContent = `WIN +${data.win} (x${data.multiplier})`;
    msg.className = 'message win';

    // Flash the machine border
    const machine = document.querySelector('.machine');
    machine.classList.add('win-flash');
    setTimeout(() => machine.classList.remove('win-flash'), 1000);
  } else {
    msg.textContent = 'No win. Try again.';
    msg.className = 'message lose';
  }

  $('spin-btn').disabled = false;
};

const sleep = ms => new Promise(r => setTimeout(r, ms));

async function animateReels(finalResult) {
  const strips = ['🍒','🍋','🔔','💎','7️⃣', '🍀'];
  const reels = [$('r0'), $('r1'), $('r2')];

  reels.forEach(r => r.classList.add('spinning'));

  const durations = [800, 1100, 1400];
  for (let i = 0; i < 3; i++) {
    const start = Date.now();
    while (Date.now() - start < durations[i]) {
      reels[i].textContent = strips[Math.floor(Math.random() * strips.length)];
      await sleep(60);
    }
    reels[i].classList.remove('spinning');
    reels[i].textContent = finalResult[i];
  }
}

function addHistoryRow(result, bet, win) {
  const ul = $('history');

  // Remove the "No spins yet" text if it's there
  if (ul.children.length === 1 && ul.children[0].textContent.includes('No spins yet')) {
    ul.innerHTML = '';
  }

  const li = document.createElement('li');
  li.innerHTML = `
    <span>${result.join(' ')} — bet ${bet}</span>
    <span style="color: ${win > 0 ? '#4ade80' : '#666'};">
      ${win > 0 ? '+' + win : '0'}
    </span>
  `;

  // Put the newest spin at the top
  ul.prepend(li);

  // Keep only the last 10
  if (ul.children.length > 10) {
    ul.removeChild(ul.lastChild);
  }
}

$('bonus-btn').onclick = async () => {
  const res = await fetch('/api/daily-bonus/', {
    method: 'POST',
    headers: { 'X-CSRFToken': getCookie('csrftoken') }
  });
  const data = await res.json();
  if (data.error) {
    alert(data.error);
  } else {
    $('balance').textContent = data.balance;
    alert('Bonus claimed! +500');
  }
};