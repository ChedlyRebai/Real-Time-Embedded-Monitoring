use rumqttc::{Client, MqttOptions, QoS};
use serde::Serialize;
use std::{thread, time::Duration};
use sysinfo::System;

#[derive(Serialize)]
struct Metrics {
    device_id: String,
    cpu: f32,
    ram: f32,
}

fn main() {
    let mut mqttoptions = MqttOptions::new("rust-agent", "localhost", 1883);
    mqttoptions.set_keep_alive(Duration::from_secs(5));

    let (client, mut connection) = Client::new(mqttoptions, 10);

    thread::spawn(move || {
        for notification in connection.iter() {
            println!("{:?}", notification);
        }
    });

    let mut system = System::new_all();

    loop {
        system.refresh_all();

        let ram_percentage = (system.used_memory() as f32 / system.total_memory() as f32) * 100.0;

        let metrics = Metrics {
            device_id: "linux-vm-01".to_string(),
            cpu: system.global_cpu_usage(),
            ram: ram_percentage,
        };

        let json = serde_json::to_string(&metrics).unwrap();
        println!("📤 Sending: {}", json);  // Debug output

        client
            .publish(
                "devices/linux-vm-01/metrics",
                QoS::AtLeastOnce,
                false,
                json,
            )
            .unwrap();

        thread::sleep(Duration::from_secs(5));
    }
}
