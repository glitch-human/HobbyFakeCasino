from django.core.management.base import BaseCommand
from slots.game import spin, calculate_payout


class Command(BaseCommand):
    help = 'Simulate spins and print RTP'

    def add_arguments(self, parser):
        parser.add_argument('--n', type=int, default=1_000_000, help='Number of spins to simulate')

    def handle(self, *args, **options):
        n = options['n']
        wagered = 0
        returned = 0
        bet = 10

        self.stdout.write(f"Running {n} spins...")

        for _ in range(n):
            wagered += bet
            result = spin()
            win, mult, kind = calculate_payout(result, bet)
            returned += win

        rtp = (returned / wagered) * 100
        self.stdout.write(self.style.SUCCESS(f"Total Wagered: {wagered}"))
        self.stdout.write(self.style.SUCCESS(f"Total Returned: {returned}"))

        # Color the output based on whether the casino loses or wins
        if rtp > 100:
            self.stdout.write(self.style.ERROR(f"RTP: {rtp:.2f}% (Player Advantage - Casino Loses!)"))
        else:
            self.stdout.write(self.style.SUCCESS(f"RTP: {rtp:.2f}% (House Edge: {100 - rtp:.2f}%)"))