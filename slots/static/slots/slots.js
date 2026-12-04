
const $ = id => document.getElementById(id);

function getCookie(name) {
    const m = document.cookie.match(
        '(^|;)\\s*' + name + '\\s*=\\s*([^;]+)'
    );
    return m ? m.pop() : '';
}

// Safely handle Django JSON responses
async function postJSON(url, body = {}) {
    const res = await fetch(url, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCookie('csrftoken')
        },
        body: JSON.stringify(body)
    });

    const contentType = res.headers.get('content-type') || '';

    if (!contentType.includes('application/json')) {
        throw new Error(
            `Invalid server response (${res.status}). Check Django URLs.`
        );
    }

    const data = await res.json();

    if (!res.ok || data.error) {
        throw new Error(data.error || `Server error ${res.status}`);
    }

    return data;
}

$('spin-btn').onclick = async () => {
    const bet = parseInt($('bet').value, 10);

    if (!bet || bet <= 0) {
        alert('Invalid bet');
        return;
    }

    const currentBalance = parseInt(
        $('balance').textContent.replace(/,/g, ''),
        10
    );

    if (bet > currentBalance) {
        alert('You do not have enough balance!');
        return;
    }

    $('spin-btn').disabled = true;
    $('message').textContent = '';

    try {
        const data = await postJSON('/api/spin/', { bet });

        await animateReels(data.result);

        $('balance').textContent = Number(data.balance).toLocaleString('en-US');

        addHistoryRow(data.result, bet, data.win);

        const msg = $('message');

        if (data.win > 0) {
            msg.textContent = `WIN +${data.win} (x${data.multiplier})`;
            msg.className = 'message win';

            const machine = document.querySelector('.machine');

            if (machine) {
                machine.classList.add('win-flash');
                setTimeout(
                    () => machine.classList.remove('win-flash'),
                    1000
                );
            }
        } else {
            msg.textContent = 'No win. Try again.';
            msg.className = 'message lose';
        }

    } catch (err) {
        alert(err.message);
    } finally {
        $('spin-btn').disabled = false;
    }
};

const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));

async function animateReels(finalResult) {
    const strips = ['🍒', '🍋', '🔔', '💎', '7️⃣', '🍀'];
    const reels = [$('r0'), $('r1'), $('r2')];

    reels.forEach(r => r.classList.add('spinning'));

    const durations = [800, 1100, 1400];

    for (let i = 0; i < 3; i++) {
        const start = Date.now();

        while (Date.now() - start < durations[i]) {
            reels[i].textContent =
                strips[Math.floor(Math.random() * strips.length)];

            await sleep(60);
        }

        reels[i].classList.remove('spinning');
        reels[i].textContent = finalResult[i];
    }
}

function addHistoryRow(result, bet, win) {
    const ul = $('history');

    if (
        ul.children.length === 1 &&
        ul.children[0].textContent.includes('No spins yet')
    ) {
        ul.innerHTML = '';
    }

    const li = document.createElement('li');

    const description = document.createElement('span');
    description.textContent = `${result.join(' ')} — bet ${bet}`;

    const winnings = document.createElement('span');
    winnings.textContent = win > 0 ? `+${win}` : '0';
    winnings.style.color = win > 0 ? '#4ade80' : '#666';

    li.append(description, winnings);
    ul.prepend(li);

    while (ul.children.length > 10) {
        ul.removeChild(ul.lastChild);
    }
}

// DAILY BONUS
$('bonus-btn').onclick = async () => {
    const btn = $('bonus-btn');
    btn.disabled = true;

    try {
        // Correct URL: Django defines /daily-bonus/
        const data = await postJSON('/daily-bonus/');

        $('balance').textContent =
            Number(data.balance).toLocaleString('en-US');

        alert('Bonus claimed! +500');

    } catch (err) {
        alert(err.message);
    } finally {
        btn.disabled = false;
    }
};
