// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

contract LandRegistry {

    struct Land {
        string landId;
        string ownerName;
        string location;
        string transactionType;
        uint256 timestamp;
    }

    mapping(string => Land) private lands;

    event LandRegistered(
        string landId,
        string ownerName,
        string location,
        string transactionType,
        uint256 timestamp
    );

    function registerLand(
        string memory _landId,
        string memory _ownerName,
        string memory _location,
        string memory _transactionType
    ) public {

        lands[_landId] = Land(
            _landId,
            _ownerName,
            _location,
            _transactionType,
            block.timestamp
        );

        emit LandRegistered(
            _landId,
            _ownerName,
            _location,
            _transactionType,
            block.timestamp
        );
    }

    function getLand(string memory _landId)
        public
        view
        returns (
            string memory,
            string memory,
            string memory,
            string memory,
            uint256
        )
    {
        Land memory land = lands[_landId];

        return (
            land.landId,
            land.ownerName,
            land.location,
            land.transactionType,
            land.timestamp
        );
    }
}