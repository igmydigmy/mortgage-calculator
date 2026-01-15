"""Simple script that calculates different mortgage outcomes and allows for easier weighing of payment options (barely any input validation btw)."""

import argparse

from dataclasses import dataclass


def parse_mortgage_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "-p",
        "--principal",
        type=int,
        required=True,
        help="The principal of the mortgage you're going to be paying.",
    )
    parser.add_argument(
        "-i",
        "--interest",
        type=float,
        required=True,
        help="The annual interest of your mortgage (in percent).",
    )
    parser.add_argument(
        "-d",
        "--down-payment",
        type=int,
        default=0,
        required=False,
        help="The down payment for the mortgage."
    )
    parser.add_argument(
        "-e",
        "--extra-payment",
        type=int,
        default=0,
        required=False,
        help="The amount extra you would regularly pay towards the principal."
    )
    parser.add_argument(
        "-t",
        "--mortgage-term",
        type=int,
        choices=[15, 20, 30],
        default=30,
        required=False,
        help="The type/term of the mortgage (default is 30).",
    )

    group = parser.add_argument_group(
        "Line of credit",
        "Optional arguments for a line of credit that would be used to help pay down the mortgage.",
    )
    group.add_argument(
        "-c",
        "--credit",
        type=int,
        required=False,
        help="The amount of credit being applied towards the mortgage principal on regular intervals"
    )
    group.add_argument(
        "-ci",
        "--credit-interest",
        type=float,
        required=False,
        help="The amount of interest that the credit incurs."
    )
    group.add_argument(
        "-cp",
        "--credit-payment",
        type=int,
        required=False,
        help="The total that will be put towards the line of credit each month"
    )
    group.add_argument(
        "-cd",
        "--credit-deductions",
        type=int,
        required=False,
        help="The total deductions that will be applied to line of credit each month (not including mortgage payments)."
    )

    return parser.parse_args()


def check_args(args: argparse.Namespace):
    credit_args = (args.credit, args.credit_interest, args.credit_payment, args.credit_deductions)

    if any(credit_args):
        if not all(credit_args):
            raise ValueError("All line of credit arguments must be provided if one of them is.")


@dataclass
class MortgageValues:
    principal: float # Mortgage principle
    interest: float # Mortgage interest
    extra_payment: float
    mortgage_term: int
    credit: float
    credit_interest: float
    credit_payment: float
    credit_deductions: float
    current_credit: float = 0
    total_interest: float = 0


class MortgageCalculator:
    def __init__(self, values: MortgageValues):
        self.current_values = values

    @classmethod
    def calculate_payments(self, principal: int, interest: float, term: int) -> float:
        term_in_months = term * 12
        monthly_decimal_interest = (interest / 12) / 100

        monthly_payment = principal * ((monthly_decimal_interest * ((1 + monthly_decimal_interest)**term_in_months)) / (((1 + monthly_decimal_interest)**term_in_months) - 1))

        print(f"The principal is ${principal}, the interest is {interest}%, the term is {term} years")
        print(f"The monthly payment is ${monthly_payment:.2f}")

        return monthly_payment

    def calculate_credit(self, monthly_payment: float):
        # Calculate using highest value just to be a little generous with interest cost.
        if self.current_values.current_credit == 0:
            self.current_values.current_credit = self.current_values.credit
            self.current_values.principal -= self.current_values.current_credit

        monthly_decimal_interest = (self.current_values.credit_interest / 12) / 100
        current_interest = (self.current_values.current_credit * monthly_decimal_interest)

        new_credit = self.current_values.current_credit + current_interest
        self.current_values.total_interest += current_interest

        new_credit -= self.current_values.credit_payment
        if 0 > new_credit:
            remaining_payment = abs(new_credit)
            new_credit = self.current_values.credit - remaining_payment
            self.current_values.principal -= self.current_values.credit

        new_credit += self.current_values.credit_deductions + monthly_payment

        self.current_values.current_credit = new_credit

    def calculate_impacts(self):
        num_months = 0
        term_in_months = self.current_values.mortgage_term * 12
        decimal_interest = self.current_values.interest / 100
        base_monthly_payment = self.calculate_payments(self.current_values.principal, self.current_values.interest, self.current_values.mortgage_term)

        while True:
            current_interest = (decimal_interest / 12) * self.current_values.principal
            current_toward_principal = base_monthly_payment - current_interest
            self.current_values.principal -= current_toward_principal + self.current_values.extra_payment

            self.current_values.total_interest += current_interest
            num_months += 1

            if self.current_values.credit >= 0:
                self.calculate_credit(base_monthly_payment)

            if self.current_values.principal <= 0 or num_months >= term_in_months:
                print(f"It took {num_months} months to pay the loan, with a total of ${self.current_values.total_interest:.2f} being paid in interest")
                if self.current_values.credit >= 0:
                    print(f"The remaining line of credit principal was ${self.current_values.current_credit:.2f}.")
                break
            if num_months >= term_in_months:
                print(f"Mortgage was not paid off in time, and had ${self.current_values.principal:.2f} left at the end of the mortgage term.")
                break


def main(args: argparse.Namespace):
    adjusted_principal = args.principal - args.down_payment
    args = MortgageValues(
        adjusted_principal,
        args.interest,
        args.extra_payment if args.extra_payment is not None else 0,
        args.mortgage_term,
        args.credit if args.credit is not None else -1,
        args.credit_interest if args.credit_interest is not None else 0,
        args.credit_payment if args.credit_payment is not None else 0,
        args.credit_deductions if args.credit_deductions is not None else 0,
    )
    calculator = MortgageCalculator(args)

    calculator.calculate_impacts()


if __name__ == "__main__":
    args = parse_mortgage_args()
    check_args(args)
    main(args)
