"""
Copyright 2018 Grid Singularity
This file is part of GSy Interface.

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU Affero General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU Affero General Public License for more details.

You should have received a copy of the GNU Affero General Public License
along with this program.  If not, see <http://www.gnu.org/licenses/>.
"""

# pylint: disable=protected-access
from decimal import Decimal
from unittest.mock import patch

import pytest

from gsy_framework.data_classes import BidOfferMatch, TraderDetails
from gsy_framework.matching_algorithms.preferred_partners_algorithm import (
    PreferredPartnersMatchingAlgorithm,
)
from tests.test_matching_algorithms import offer_factory, bid_factory


@pytest.mark.skip("Preferred trading partners feature disabled.")
class TestPreferredPartnersMatchingAlgorithm:
    """Tester class for the PreferredPartnersMatchingAlgorithm."""

    @staticmethod
    def test_get_matches_recommendations():
        """Test the main interface of the algorithm.
        Pass supported format data and receive correct results
        """
        offer = offer_factory().serializable_dict()
        bid = bid_factory().serializable_dict()
        bid["requirements"] = {"requirements": [{"trading_partners": [offer["seller"]["uuid"]]}]}
        data = {"market": {"2021-10-06T12:00": {"bids": [bid], "offers": [offer]}}}
        assert PreferredPartnersMatchingAlgorithm.get_matches_recommendations(data) == [
            BidOfferMatch(
                bid=bid,
                offer=offer,
                market_id="market",
                trade_rate=bid["energy_rate"],
                selected_energy=30,
                time_slot="2021-10-06T12:00",
                matching_requirements={
                    "bid_requirement": {"trading_partners": [offer["seller"]["uuid"]]},
                    "offer_requirement": {},
                },
            ).serializable_dict()
        ]

    @staticmethod
    def test_get_energy_and_clearing_rate():
        offer = offer_factory().serializable_dict()
        assert PreferredPartnersMatchingAlgorithm._get_required_energy_and_rate_from_order(
            order=offer, order_requirement={}
        ) == (offer["energy"], offer["energy_rate"])

        order_requirement = {"energy": 10, "price": 1}
        assert PreferredPartnersMatchingAlgorithm._get_required_energy_and_rate_from_order(
            order=offer, order_requirement=order_requirement
        ) == (
            order_requirement["energy"],
            order_requirement["price"] / order_requirement["energy"],
        )

    @staticmethod
    def test_get_actors_mapping():
        offers = [
            offer_factory(
                {
                    "id": f"id-{index}",
                    "seller": TraderDetails(
                        uuid=f"seller_id-{index}",
                        name=f"seller-{index}",
                        origin_uuid=f"seller_id-{index}",
                        origin=f"seller-{index}",
                    ),
                }
            ).serializable_dict()
            for index in range(3)
        ]
        offers.append(
            offer_factory(
                {
                    "seller": TraderDetails(
                        uuid=offers[0]["seller"]["uuid"],
                        name=offers[0]["seller"]["name"],
                        origin_uuid="different_origin_id",
                        origin="different_origin",
                    )
                }
            ).serializable_dict()
        )
        assert PreferredPartnersMatchingAlgorithm._get_actor_to_offers_mapping(offers) == {
            "seller_id-0": [offers[0], offers[3]],
            "seller_id-1": [offers[1]],
            "seller_id-2": [offers[2]],
            "different_origin_id": [offers[3]],
        }

    @staticmethod
    def test_can_order_be_matched():
        bid = bid_factory().serializable_dict()
        bid["requirements"] = [{"energy_type": ["green"]}]
        offer = offer_factory().serializable_dict()
        assert (
            PreferredPartnersMatchingAlgorithm._can_order_be_matched(
                bid=bid, offer=offer, bid_requirement=bid["requirements"][0], offer_requirement={}
            )
            is False
        )

        offer["attributes"] = {"energy_type": "green"}
        assert (
            PreferredPartnersMatchingAlgorithm._can_order_be_matched(
                bid=bid, offer=offer, bid_requirement=bid["requirements"][0], offer_requirement={}
            )
            is True
        )

        offer["energy_rate"] = bid["energy_rate"] + 0.1
        assert (
            PreferredPartnersMatchingAlgorithm._can_order_be_matched(
                bid=bid, offer=offer, bid_requirement=bid["requirements"][0], offer_requirement={}
            )
            is False
        )


class TestPreferredPartnersEnergies:
    """Test the energy calculations, which do not depend on the disabled requirements feature."""

    @staticmethod
    def _create_order(order_id: str, energy_rate: float, energy: float, **kwargs):
        return {"id": order_id, "energy_rate": energy_rate, "energy": energy, **kwargs}

    @patch.object(PreferredPartnersMatchingAlgorithm, "_can_order_be_matched", return_value=True)
    def test_energies_are_subtracted_without_floating_point_errors(self, _can_be_matched_mock):
        requirement = {"trading_partners": ["seller"], "energy": 0.3}
        bid = self._create_order("bid", 30, 0.3, buyer={"uuid": "buyer"})
        bid["requirements"] = [requirement]
        offers = [
            self._create_order(f"offer{i}", 10, energy, seller={"uuid": "seller"})
            for i, energy in enumerate((0.1, 0.2))
        ]
        matches = PreferredPartnersMatchingAlgorithm.get_matches_recommendations(
            {"market": {"2021-10-06T12:00": {"bids": [bid], "offers": offers}}}
        )
        # With floats the available bid energy after the first match is 0.19999999999999998, and
        # the second offer is not matched.
        assert sorted(match["selected_energy"] for match in matches) == [0.1, 0.2]
        assert requirement["energy"] == 0
        assert isinstance(requirement["energy"], float)

    def test_required_rate_is_a_float(self):
        energy, rate = PreferredPartnersMatchingAlgorithm._get_required_energy_and_rate_from_order(
            order=self._create_order("bid", 30, 1), order_requirement={"energy": 0.1, "price": 0.3}
        )
        assert (energy, rate) == (Decimal("0.1"), 3.0)
        assert isinstance(rate, float)
