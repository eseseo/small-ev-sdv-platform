// 소형 EV SDV 플랫폼 architecture v0.2 - structural starter; NOT parser-validated.
// IDs correspond to HTML architecture overview, not a complete allocation model.
package SEV_Architecture_v02 {
    part def CentralComputer;
    part def FrontZone;
    part def RearZone;
    part def CommunicationModule;
    part def ADASComputeCandidate;
    part def BrakeECU;
    part def SteeringECU;
    part def VehicleControlECU;
    part def BatteryManagementECU;
    part def AirbagECU;
    part def ChargingSystem;
    part def CloudPlatform;

    part def LiteVehicle {
        part central : CentralComputer;
        part front : FrontZone;
        part rear : RearZone;
        part connectivity : CommunicationModule;
        part adas : ADASComputeCandidate;
        part brake : BrakeECU;
        part steering : SteeringECU;
        part vehicleControl : VehicleControlECU;
        part battery : BatteryManagementECU;
        part airbag : AirbagECU;
        part charging : ChargingSystem;
    }
    part lite : LiteVehicle;
    part cloud : CloudPlatform;
    // TODO: typed ports/interfaces; functional allocation; requirements;
    // scenarios, states and verification relationships; Standard variation.
}
