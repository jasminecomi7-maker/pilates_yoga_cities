//
//  Item.swift
//  Pilates & Yoga Aggregator
//
//  Created by Jasmine Comi on 31/07/2026.
//

import Foundation
import SwiftData

@Model
final class Item {
    var timestamp: Date
    
    init(timestamp: Date) {
        self.timestamp = timestamp
    }
}
