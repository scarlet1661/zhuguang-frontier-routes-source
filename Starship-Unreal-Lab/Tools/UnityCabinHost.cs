using UnityEngine;
using Wayfarer.Game;
using Wayfarer.Presentation;
namespace Wayfarer.ApplicationModel
{
    // Test-only data container. No Start/Initialize, file paths or persistence.
    // Copied as GameRoot.cs ONLY into Intermediate/UnityReadOnlyExport.
    public sealed class GameRoot:MonoBehaviour
    {
        public Transform Ship,Fixtures;
        public ShipPresentation Mechanism;
        public CargoPresentation Cargo;
        public GameSession Session {get;set;}
        public FlightController Flight {get;set;}
        public bool EmergencyLighting=>(Session.Stage=="fault"||ColdChain.Broken(Session.Data))&&(D.B(Session.Voyage,"legacy")||Flight.Dock=="");
    }
}
